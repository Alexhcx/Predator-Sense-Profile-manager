"""Data models and helpers for PredatorSense profiles and user apps."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


OP_MODE_LABELS: dict[int, str] = {
    0: "Silencioso",
    1: "Equilibrado",
    2: "Desempenho",
    3: "Desempenho+",
    4: "Turbo",
    5: "Eco",
    6: "Eco (Bateria)",
}

FAN_MODE_LABELS: dict[int, str] = {
    0: "Auto",
    1: "Personalizado",
    2: "Máximo",
}


@dataclass
class SyncState:
    """Current connection state with PredatorSense."""

    live_connected: bool = False
    mqtt_port: int | None = None
    last_message: str = ""


@dataclass
class ConflictInfo:
    """Represents a duplicate executable conflict across profiles."""

    exe_name: str
    other_profile_index: int
    other_profile_name: str
    other_app_path: str
    blocks_current: bool  # True if other profile has a lower index (wins in PredatorSense findIndex)


def normalize_exe_path(path_str: str) -> str:
    """Normalize a Windows path while preserving standard backslashes."""
    cleaned = path_str.strip().strip('"')
    if not cleaned:
        return ""
    try:
        return str(Path(cleaned))
    except Exception:
        return cleaned


def extract_exe_name(path_str: str) -> str:
    """Return lowercase executable filename (e.g. 'underrail.exe')."""
    return Path(path_str).name.lower()


def make_user_app_entry(exe_path: str, display_name: str | None = None) -> dict[str, Any]:
    """Create a UserAppInfo.json entry matching PredatorSense's exact schema."""
    norm = normalize_exe_path(exe_path)
    stem = Path(norm).stem
    return {
        "id": norm,
        "display": (display_name or stem).removesuffix(".exe"),
        "packageInstallPath": "",
        "linkTargetParsingPath": norm,
    }


def find_profile_conflicts(
    profiles: list[dict[str, Any]],
    target_profile_index: int,
    exe_path: str,
) -> list[ConflictInfo]:
    """Check if an executable name already appears in any other profile.

    PredatorSense's Scenario.startMonitoring() uses Array.prototype.findIndex()
    and checks `app.toLowerCase().indexOf(exeName) >= 0`. Therefore, if an exe
    exists in an earlier enabled profile, it shadows later profiles.
    """
    exe_name = extract_exe_name(exe_path)
    if not exe_name:
        return []

    conflicts: list[ConflictInfo] = []
    for idx, prof in enumerate(profiles):
        if idx == target_profile_index:
            continue
        for existing in prof.get("appNames", []):
            if exe_name in existing.lower() or extract_exe_name(existing) == exe_name:
                conflicts.append(
                    ConflictInfo(
                        exe_name=exe_name,
                        other_profile_index=idx,
                        other_profile_name=str(prof.get("name", f"Perfil {idx + 1}")),
                        other_app_path=existing,
                        blocks_current=idx < target_profile_index and bool(prof.get("enabled", True)),
                    )
                )
                break
    return conflicts


def profile_summary(profile: dict[str, Any]) -> str:
    """Return a concise human-readable summary of a profile's hardware settings."""
    op_mode = OP_MODE_LABELS.get(profile.get("opMode", -1), f"Modo {profile.get('opMode')}")
    fan_ctrl = profile.get("fanControl") or {}
    fan_mode = FAN_MODE_LABELS.get(fan_ctrl.get("mode", -1), "Fan")
    return f"{op_mode} • Fan: {fan_mode}"
