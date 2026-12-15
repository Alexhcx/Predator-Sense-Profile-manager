"""Live MQTT-over-WebSocket RPC client for Acer PredatorSense (DDSC protocol).

PredatorSense (Electron main process) hosts an Aedes MQTT broker over WSS at:
    wss://localhost:15150/mqtt (incrementing port on EADDRINUSE)

RPC calls are sent to topic `call_PWARuntime` with payload:
    {"callId": "<id>", "fnName": "ddsc", "param": ["<module>", "<func>", [<args...>]]}

Responses arrive on topic `reply_PWARuntime` with payload:
    {"callId": "<id>", "reason": "fromFunction", "result": <value>}
"""

from __future__ import annotations

import json
import socket
import ssl
import threading
import time
from typing import Any, Callable

import paho.mqtt.client as mqtt

from .i18n import tr


DEFAULT_PORT_START = 15150
DEFAULT_PORT_SCAN_COUNT = 6

TOPIC_CALL_PWA = "call_PWARuntime"
TOPIC_REPLY_PWA = "reply_PWARuntime"
TOPIC_BROADCAST_PWA = "broadcast_PWARuntime"


class PredatorMqttError(RuntimeError):
    """Raised when live MQTT RPC communication with PredatorSense fails."""


class PredatorMqttClient:
    """Thread-safe MQTT-over-WSS client for PredatorSense's internal DDSC API."""

    def __init__(
        self,
        port_start: int = DEFAULT_PORT_START,
        port_scan_count: int = DEFAULT_PORT_SCAN_COUNT,
        on_scenario_broadcast: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self._port_start = port_start
        self._port_scan_count = port_scan_count
        self._on_scenario_broadcast = on_scenario_broadcast

        self._client: mqtt.Client | None = None
        self._connected = False
        self._port: int | None = None

        self._lock = threading.Lock()
        self._call_counter = 0
        self._pending: dict[str, tuple[threading.Event, list[Any]]] = {}
        self._connect_event = threading.Event()
        self._connect_error: str | None = None
        self._client_id = f"PredatorProfileMgr_{int(time.time() * 1000)}"

    @property
    def is_connected(self) -> bool:
        return self._connected and self._client is not None

    @property
    def port(self) -> int | None:
        return self._port if self._connected else None

    @staticmethod
    def _is_tcp_port_open(host: str, port: int, timeout: float = 0.25) -> bool:
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except OSError:
            return False

    def _find_open_ports(self) -> list[int]:
        open_ports: list[int] = []
        for port in range(self._port_start, self._port_start + self._port_scan_count):
            if self._is_tcp_port_open("localhost", port):
                open_ports.append(port)
        return open_ports

    def connect(self, timeout: float = 3.0) -> bool:
        """Attempt to connect to PredatorSense's live MQTT broker."""
        self.disconnect()

        open_ports = self._find_open_ports()
        if not open_ports:
            return False

        for port in open_ports:
            if self._try_connect_port(port, timeout=timeout):
                return True
        return False

    def _try_connect_port(self, port: int, timeout: float) -> bool:
        self._connect_event.clear()
        self._connect_error = None
        self._client_id = f"PredatorProfileMgr_{int(time.time() * 1000)}"

        client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=self._client_id,
            transport="websockets",
        )
        client.ws_set_options(path="/mqtt")

        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        client.tls_set_context(ssl_ctx)

        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message

        try:
            client.connect("localhost", port, keepalive=30)
            client.loop_start()
        except Exception as exc:
            self._connect_error = str(exc)
            try:
                client.loop_stop()
            except Exception:
                pass
            return False

        if not self._connect_event.wait(timeout=timeout) or not self._connected:
            try:
                client.loop_stop()
                client.disconnect()
            except Exception:
                pass
            return False

        self._client = client
        self._port = port

        # Verify this broker is actually PredatorSense by querying getScenario
        try:
            res = self.call_ddsc("scenario", "getScenario", [], timeout=timeout)
            if isinstance(res, dict) and "profiles" in res:
                return True
        except Exception:
            pass

        self.disconnect()
        return False

    def disconnect(self) -> None:
        client = self._client
        self._client = None
        self._connected = False
        self._port = None
        if client is not None:
            try:
                client.loop_stop()
            except Exception:
                pass
            try:
                client.disconnect()
            except Exception:
                pass

    def _on_connect(
        self,
        client: mqtt.Client,
        userdata: Any,
        flags: Any,
        reason_code: Any,
        properties: Any = None,
    ) -> None:
        if reason_code == 0 or getattr(reason_code, "is_failure", True) is False:
            self._connected = True
            client.subscribe(TOPIC_REPLY_PWA)
            client.subscribe(TOPIC_BROADCAST_PWA)
        else:
            self._connected = False
            self._connect_error = f"MQTT connect failed: {reason_code}"
        self._connect_event.set()

    def _on_disconnect(
        self,
        client: mqtt.Client,
        userdata: Any,
        disconnect_flags: Any,
        reason_code: Any,
        properties: Any = None,
    ) -> None:
        self._connected = False

    def _on_message(self, client: mqtt.Client, userdata: Any, msg: mqtt.MQTTMessage) -> None:
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
        except Exception:
            return

        if msg.topic == TOPIC_REPLY_PWA:
            call_id = str(payload.get("callId", ""))
            with self._lock:
                waiter = self._pending.pop(call_id, None)
            if waiter is not None:
                event, box = waiter
                box.append(payload)
                event.set()
        elif msg.topic == TOPIC_BROADCAST_PWA:
            if payload.get("sourceClientId") == self._client_id:
                return
            if payload.get("eventType") == "ScenarioChanged" and self._on_scenario_broadcast:
                params = payload.get("param")
                if isinstance(params, list) and params and isinstance(params[0], dict):
                    try:
                        self._on_scenario_broadcast(params[0])
                    except Exception:
                        pass

    def call_ddsc(
        self,
        module_name: str,
        func_name: str,
        args: list[Any] | None = None,
        timeout: float = 4.0,
    ) -> Any:
        """Invoke a PredatorSense DDSC method over MQTT RPC and return its result."""
        if not self.is_connected or self._client is None:
            raise PredatorMqttError(tr("err_mqtt_not_connected"))

        with self._lock:
            self._call_counter += 1
            call_id = f"pm_{self._call_counter}_{int(time.time() * 1000)}"
            event = threading.Event()
            box: list[Any] = []
            self._pending[call_id] = (event, box)

        req = {
            "callId": call_id,
            "fnName": "ddsc",
            "param": [module_name, func_name, args or []],
        }
        info = self._client.publish(TOPIC_CALL_PWA, json.dumps(req))
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            with self._lock:
                self._pending.pop(call_id, None)
            raise PredatorMqttError(tr("err_mqtt_publish", rc=info.rc))

        if not event.wait(timeout=timeout):
            with self._lock:
                self._pending.pop(call_id, None)
            raise PredatorMqttError(
                tr("err_mqtt_timeout", module=module_name, func=func_name)
            )

        resp = box[0]
        if resp.get("reason") == "noImplement":
            raise PredatorMqttError(
                tr("err_mqtt_not_impl", module=module_name, func=func_name)
            )
        return resp.get("result")

    # High-level PredatorSense helpers

    def get_scenario(self, timeout: float = 4.0) -> dict[str, Any]:
        result = self.call_ddsc("scenario", "getScenario", [], timeout=timeout)
        if not isinstance(result, dict):
            raise PredatorMqttError(tr("err_mqtt_invalid_scenario"))
        return result

    def set_and_save_scenario(self, scenario: dict[str, Any], timeout: float = 4.0) -> None:
        self.call_ddsc("scenario", "setScenario", [scenario], timeout=timeout)
        self.call_ddsc("scenario", "saveScenario", [], timeout=timeout)

    def get_user_apps(self, timeout: float = 4.0) -> list[dict[str, Any]]:
        result = self.call_ddsc("appCenter", "getUserApps", [], timeout=timeout)
        return result if isinstance(result, list) else []

    def set_user_apps(self, user_apps: list[dict[str, Any]], timeout: float = 4.0) -> None:
        self.call_ddsc("appCenter", "setUserApps", [user_apps], timeout=timeout)
