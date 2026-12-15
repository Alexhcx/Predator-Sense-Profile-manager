"""Hybrid PredatorSense profile storage: live MQTT RPC + safe offline JSON fallback."""

from __future__ import annotations

import copy
import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from .i18n import tr
from .models import (
    ConflictInfo,
    SyncState,
    extract_exe_name,
    find_profile_conflicts,
    make_user_app_entry,
    normalize_exe_path,
)
from .mqtt_client import PredatorMqttClient, PredatorMqttError


DEFAULT_PROFILE_POOL_DIR = Path(r"C:\ProgramData\OEM\PredatorSense\ProfilePool")
DEFAULT_BACKUP_ROOT = (
    Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    / "PredatorProfileManager"
    / "backups"
)
MAX_BACKUPS = 25


class PredatorStorageError(RuntimeError):
    """Raised when reading or writing PredatorSense configuration fails."""


class PredatorSenseStore:
    """Manages PredatorSense Scenario profiles and UserAppInfo with live sync."""

    def __init__(
        self,
        profile_pool_dir: Path | None = None,
        backup_root: Path | None = None,
        mqtt_client: PredatorMqttClient | None = None,
        on_external_scenario_change: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self.profile_pool_dir = Path(profile_pool_dir or DEFAULT_PROFILE_POOL_DIR)
        self.config_path = self.profile_pool_dir / "config.json"
        self.user_apps_path = self.profile_pool_dir / "UserAppInfo.json"
        self.backup_root = Path(backup_root or DEFAULT_BACKUP_ROOT)

        self._on_external_change = on_external_scenario_change
        self.mqtt = mqtt_client or PredatorMqttClient(
            on_scenario_broadcast=self._handle_mqtt_scenario_broadcast
        )

        self.scenario: dict[str, Any] = {"active": 0, "select": 0, "profiles": []}
        self.user_apps: list[dict[str, Any]] = []
        self.sync_state = SyncState()

    def _handle_mqtt_scenario_broadcast(self, new_scenario: dict[str, Any]) -> None:
        if isinstance(new_scenario, dict) and "profiles" in new_scenario:
            self.scenario = copy.deepcopy(new_scenario)
            if self._on_external_change:
                self._on_external_change(self.scenario)

    def connect_live(self, timeout: float = 2.5) -> bool:
        """Attempt live MQTT connection to a running PredatorSense process."""
        connected = self.mqtt.connect(timeout=timeout)
        self.sync_state.live_connected = connected
        self.sync_state.mqtt_port = self.mqtt.port
        if connected:
            self.sync_state.last_message = tr(
                "sync_connected_live", port=self.mqtt.port
            )
        else:
            self.sync_state.last_message = tr("sync_not_detected_offline")
        return connected

    def disconnect(self) -> None:
        self.mqtt.disconnect()
        self.sync_state.live_connected = False
        self.sync_state.mqtt_port = None

    def load(self, try_live: bool = True) -> SyncState:
        """Load Scenario profiles and UserApps, preferring live MQTT if available."""
        if try_live and not self.mqtt.is_connected:
            self.connect_live()

        if self.mqtt.is_connected:
            try:
                self.scenario = copy.deepcopy(self.mqtt.get_scenario())
                self.user_apps = copy.deepcopy(self.mqtt.get_user_apps())
                self.sync_state.live_connected = True
                self.sync_state.mqtt_port = self.mqtt.port
                self.sync_state.last_message = tr(
                    "sync_loaded_live", port=self.mqtt.port
                )
                return self.sync_state
            except PredatorMqttError as exc:
                self.mqtt.disconnect()
                self.sync_state.live_connected = False
                self.sync_state.mqtt_port = None
                self.sync_state.last_message = tr("sync_fallback_offline", err=exc)

        # Offline fallback: read JSON directly from ProfilePool
        self._load_offline()
        return self.sync_state

    def _load_offline(self) -> None:
        if not self.config_path.exists():
            raise PredatorStorageError(
                tr("err_config_not_found", path=self.config_path)
            )
        try:
            config_data = json.loads(self.config_path.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            raise PredatorStorageError(
                tr("err_config_read", path=self.config_path, err=exc)
            ) from exc

        scenario = config_data.get("Scenario")
        if not isinstance(scenario, dict) or not isinstance(scenario.get("profiles"), list):
            raise PredatorStorageError(tr("err_scenario_missing"))
        self.scenario = copy.deepcopy(scenario)

        if self.user_apps_path.exists():
            try:
                loaded_apps = json.loads(self.user_apps_path.read_text(encoding="utf-8-sig"))
                self.user_apps = loaded_apps if isinstance(loaded_apps, list) else []
            except Exception:
                self.user_apps = []
        else:
            self.user_apps = []

        self.sync_state.live_connected = False
        self.sync_state.mqtt_port = None
        if not self.sync_state.last_message:
            self.sync_state.last_message = tr("sync_loaded_offline")

    def create_backup(self, manual: bool = False) -> Path | None:
        """Create a timestamped backup of config.json and UserAppInfo.json."""
        if not self.config_path.exists():
            if manual:
                raise PredatorStorageError(
                    tr("err_config_not_found", path=self.config_path)
                )
            return None
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")[:-3]
        folder_name = f"{timestamp}_manual" if manual else timestamp
        dest_dir = self.backup_root / folder_name
        dest_dir.mkdir(parents=True, exist_ok=True)

        shutil.copy2(self.config_path, dest_dir / "config.json")
        if self.user_apps_path.exists():
            shutil.copy2(self.user_apps_path, dest_dir / "UserAppInfo.json")

        self._prune_old_backups()
        return dest_dir

    def _prune_old_backups(self) -> None:
        if not self.backup_root.exists():
            return
        dirs = sorted(
            [p for p in self.backup_root.iterdir() if p.is_dir()],
            key=lambda p: p.name,
            reverse=True,
        )
        for old in dirs[MAX_BACKUPS:]:
            shutil.rmtree(old, ignore_errors=True)

    def list_backups(self) -> list[Path]:
        """List available backup directories newest-first."""
        if not self.backup_root.exists():
            return []
        return sorted(
            [p for p in self.backup_root.iterdir() if p.is_dir() and (p / "config.json").exists()],
            key=lambda p: p.name,
            reverse=True,
        )

    def restore_backup(self, backup_dir: Path) -> SyncState:
        """Restore config.json and UserAppInfo.json from a backup directory."""
        src_cfg = backup_dir / "config.json"
        if not src_cfg.exists():
            raise PredatorStorageError(tr("err_backup_invalid", path=src_cfg))

        # Backup current state before overwriting
        self.create_backup()

        cfg_data = json.loads(src_cfg.read_text(encoding="utf-8-sig"))
        restored_scenario = cfg_data.get("Scenario")
        if not isinstance(restored_scenario, dict) or not isinstance(
            restored_scenario.get("profiles"), list
        ):
            raise PredatorStorageError(tr("err_backup_no_scenario"))

        src_apps = backup_dir / "UserAppInfo.json"
        restored_apps: list[dict[str, Any]] = []
        if src_apps.exists():
            loaded = json.loads(src_apps.read_text(encoding="utf-8-sig"))
            if isinstance(loaded, list):
                restored_apps = loaded

        self.scenario = copy.deepcopy(restored_scenario)
        self.user_apps = copy.deepcopy(restored_apps)

        if self.mqtt.is_connected:
            try:
                self.mqtt.set_and_save_scenario(self.scenario)
                self.mqtt.set_user_apps(self.user_apps)
                self.sync_state.last_message = tr(
                    "sync_backup_restored_live", name=backup_dir.name
                )
                return self.sync_state
            except PredatorMqttError:
                self.mqtt.disconnect()
                self.sync_state.live_connected = False
                self.sync_state.mqtt_port = None

        self._atomic_write_text(
            self.config_path,
            json.dumps(cfg_data, indent="\t", ensure_ascii=False),
        )
        if src_apps.exists():
            self._atomic_write_text(
                self.user_apps_path,
                json.dumps(restored_apps, ensure_ascii=False, separators=(",", ":")),
            )
        self.sync_state.last_message = tr(
            "sync_backup_restored_offline", name=backup_dir.name
        )
        return self.sync_state

    def save(self) -> SyncState:
        """Persist current scenario & user_apps via live MQTT or offline JSON."""
        self.create_backup()
        lost_live = False

        if self.mqtt.is_connected:
            try:
                self.mqtt.set_and_save_scenario(self.scenario)
                self.mqtt.set_user_apps(self.user_apps)
                self.sync_state.live_connected = True
                self.sync_state.mqtt_port = self.mqtt.port
                self.sync_state.last_message = tr(
                    "sync_saved_live", port=self.mqtt.port
                )
                return self.sync_state
            except PredatorMqttError as exc:
                self.mqtt.disconnect()
                self.sync_state.live_connected = False
                self.sync_state.mqtt_port = None
                self.sync_state.last_message = tr("sync_lost_live_saved_json", err=exc)
                lost_live = True

        self._save_offline(preserve_message=lost_live)
        return self.sync_state

    def _save_offline(self, preserve_message: bool = False) -> None:
        if not self.config_path.exists():
            raise PredatorStorageError(
                tr("err_config_write_missing", path=self.config_path)
            )
        config_data = json.loads(self.config_path.read_text(encoding="utf-8-sig"))
        config_data["Scenario"] = copy.deepcopy(self.scenario)

        # Match electron-store formatting (tab-indented JSON)
        self._atomic_write_text(
            self.config_path,
            json.dumps(config_data, indent="\t", ensure_ascii=False),
        )
        self._atomic_write_text(
            self.user_apps_path,
            json.dumps(self.user_apps, ensure_ascii=False, separators=(",", ":")),
        )
        if not preserve_message:
            self.sync_state.last_message = tr("sync_saved_offline")

    @staticmethod
    def _atomic_write_text(target: Path, content: str) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), prefix=".tmp_ps_")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
                handle.write(content)
            os.replace(tmp_name, target)
        except Exception:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

    # Profile manipulation helpers

    @property
    def profiles(self) -> list[dict[str, Any]]:
        return self.scenario.setdefault("profiles", [])

    def get_profile(self, index: int) -> dict[str, Any]:
        return self.profiles[index]

    def set_profile_enabled(self, index: int, enabled: bool) -> SyncState:
        self.profiles[index]["enabled"] = bool(enabled)
        return self.save()

    def get_conflicts(self, profile_index: int, exe_path: str) -> list[ConflictInfo]:
        return find_profile_conflicts(self.profiles, profile_index, exe_path)

    def add_apps_to_profile(
        self,
        profile_index: int,
        exe_paths: list[str],
        remove_from_other_profiles: bool = False,
        display_names: dict[str, str] | None = None,
    ) -> tuple[list[str], list[str]]:
        """Add executable paths to a profile and sync UserAppInfo.

        Returns (added_paths, skipped_duplicates).
        """
        profile = self.profiles[profile_index]
        app_names: list[str] = profile.setdefault("appNames", [])
        existing_lower = {p.lower() for p in app_names}

        added: list[str] = []
        skipped: list[str] = []
        display_names = display_names or {}

        for raw in exe_paths:
            norm = normalize_exe_path(raw)
            if not norm or not norm.lower().endswith(".exe"):
                continue
            low = norm.lower()
            if low in existing_lower:
                skipped.append(norm)
                continue

            if remove_from_other_profiles:
                exe_name = extract_exe_name(norm)
                for idx, other in enumerate(self.profiles):
                    if idx == profile_index:
                        continue
                    other_apps = other.get("appNames", [])
                    other["appNames"] = [
                        p
                        for p in other_apps
                        if p.lower() != low and extract_exe_name(p) != exe_name
                    ]

            app_names.append(norm)
            existing_lower.add(low)
            added.append(norm)
            self._ensure_user_app(norm, display_names.get(norm) or display_names.get(raw))

        if added:
            self.save()
        return added, skipped

    def remove_apps_from_profile(self, profile_index: int, exe_paths: list[str]) -> int:
        """Remove executable paths from a profile. Returns number removed."""
        profile = self.profiles[profile_index]
        to_remove = {normalize_exe_path(p).lower() for p in exe_paths}
        original = profile.get("appNames", [])
        filtered = [p for p in original if p.lower() not in to_remove]
        removed_count = len(original) - len(filtered)
        if removed_count > 0:
            profile["appNames"] = filtered
            self._cleanup_unused_user_apps(to_remove)
            self.save()
        return removed_count

    def move_apps(
        self,
        source_profile_index: int,
        target_profile_index: int,
        exe_paths: list[str],
    ) -> int:
        """Move executable paths from one profile to another. Returns moved count."""
        if source_profile_index == target_profile_index:
            return 0
        src = self.profiles[source_profile_index]
        dst = self.profiles[target_profile_index]
        to_move = {normalize_exe_path(p).lower() for p in exe_paths}

        src_apps = src.get("appNames", [])
        dst_apps = dst.setdefault("appNames", [])
        dst_lower = {p.lower() for p in dst_apps}

        moved = 0
        kept_src: list[str] = []
        for path in src_apps:
            if path.lower() in to_move:
                if path.lower() not in dst_lower:
                    dst_apps.append(path)
                    dst_lower.add(path.lower())
                moved += 1
            else:
                kept_src.append(path)

        if moved > 0:
            src["appNames"] = kept_src
            self.save()
        return moved

    def _ensure_user_app(self, exe_path: str, display_name: str | None = None) -> None:
        low = exe_path.lower()
        for entry in self.user_apps:
            target = str(entry.get("linkTargetParsingPath", "")).lower()
            entry_id = str(entry.get("id", "")).lower()
            if target == low or entry_id == low:
                return
        self.user_apps.append(make_user_app_entry(exe_path, display_name))

    def _cleanup_unused_user_apps(self, candidate_paths_lower: set[str]) -> None:
        still_used: set[str] = set()
        for prof in self.profiles:
            for p in prof.get("appNames", []):
                still_used.add(p.lower())

        remove_set = candidate_paths_lower - still_used
        if not remove_set:
            return
        self.user_apps = [
            entry
            for entry in self.user_apps
            if str(entry.get("linkTargetParsingPath", "")).lower() not in remove_set
            and str(entry.get("id", "")).lower() not in remove_set
        ]
