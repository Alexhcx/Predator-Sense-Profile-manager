"""Windows shortcut (.lnk / .url Steam) resolver and smart game folder .exe scanner."""

from __future__ import annotations

import configparser
import ctypes
import os
import re
import sys
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path


# Directories to skip when scanning a game folder for executables
SKIP_DIR_NAMES = {
    "_commonredist",
    "commonredist",
    "redist",
    "redistributables",
    "directx",
    "vcredist",
    "dotnet",
    "installers",
    "support",
    "__installer",
    "paks",
    "movies",
    "audio",
    "sound",
    "sounds",
    "music",
    "textures",
    "shaders",
    "localization",
    "locales",
    "lang",
    "docs",
    "documentation",
    "licenses",
    "thirdparty",
    ".git",
    "__pycache__",
    "node_modules",
    "crashreportclient",
    "easyanticheat",
    "battleye",
}

# Patterns for non-game auxiliary executables (strong negative score)
NOISE_EXE_PATTERNS = [
    r"^unins\d*",
    r"uninstall",
    r"^setup",
    r"installer",
    r"vcredist",
    r"vc_redist",
    r"dxsetup",
    r"^ndp\d",
    r"ue\d*prereq",
    r"prereqsetup",
    r"crash",
    r"bugsplat",
    r"bugreport",
    r"errorreport",
    r"report",
    r"easyanticheat",
    r"battleye",
    r"beservice",
    r"beclient",
    r"updater",
    r"patcher",
    r"cefsubprocess",
    r"browser.*subprocess",
    r"webhelper",
    r"overlay",
    r"redist",
    r"^7z",
    r"activation",
    r"dedicated",
    r"server",
    r"benchmark",
    r"diagnostics",
    r"cleanup",
    r"touchup",
    r"webview",
    r"crashpad",
    r"dotnet",
    r"openal",
    r"physx",
    r"steamservice",
    r"epicwebhelper",
]
_NOISE_RE = re.compile("|".join(NOISE_EXE_PATTERNS), re.IGNORECASE)

# Mildly penalized launcher/config helpers (still usable, just ranked below main game exe)
LAUNCHER_RE = re.compile(
    r"(launcher|config|settings|setup|modmanager|editor|tool|helper|boot)",
    re.IGNORECASE,
)

# High-confidence Unreal Engine shipping binary pattern
UNREAL_SHIPPING_RE = re.compile(
    r"-(win64|win32|wingdk)-shipping\.exe$",
    re.IGNORECASE,
)


@dataclass
class ExecutableCandidate:
    """An .exe discovered inside a scanned folder, ranked by likelihood of being the game."""

    path: Path
    relative_path: str
    size_bytes: int
    score: int
    tag: str
    recommended: bool = False
    is_noise: bool = False

    @property
    def size_label(self) -> str:
        if self.size_bytes >= 1024 * 1024:
            return f"{self.size_bytes / (1024 * 1024):.1f} MB"
        if self.size_bytes >= 1024:
            return f"{self.size_bytes / 1024:.0f} KB"
        return f"{self.size_bytes} B"


@dataclass
class DropResolution:
    """Result of resolving a dropped file, shortcut, or folder."""

    direct_exes: list[Path]
    folders_to_scan: list[tuple[Path, str | None]]  # (folder_path, optional_display_label)
    warnings: list[str]


# ---------------------------------------------------------------------------
# Pure-Python Windows COM IShellLinkW .lnk resolver (zero external deps)
# ---------------------------------------------------------------------------


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


def _make_guid(guid_str: str) -> _GUID:
    parts = guid_str.strip("{}").split("-")
    d1 = int(parts[0], 16)
    d2 = int(parts[1], 16)
    d3 = int(parts[2], 16)
    tail = bytes.fromhex(parts[3] + parts[4])
    return _GUID(d1, d2, d3, (ctypes.c_ubyte * 8)(*tail))


_CLSID_SHELL_LINK = _make_guid("{00021401-0000-0000-C000-000000000046}")
_IID_ISHELL_LINK_W = _make_guid("{000214F9-0000-0000-C000-000000000046}")
_IID_IPERSIST_FILE = _make_guid("{0000010B-0000-0000-C000-000000000046}")
_CLSCTX_INPROC_SERVER = 0x1
_STGM_READ = 0x0


def resolve_lnk_shortcut(lnk_path: Path) -> Path | None:
    """Resolve a Windows .lnk shortcut to its target path using COM IShellLinkW."""
    if sys.platform != "win32" or not lnk_path.exists():
        return None

    ole32 = ctypes.windll.ole32
    ole32.CoInitialize(None)
    shell_link = ctypes.c_void_p()
    persist_file = ctypes.c_void_p()

    try:
        hr = ole32.CoCreateInstance(
            ctypes.byref(_CLSID_SHELL_LINK),
            None,
            _CLSCTX_INPROC_SERVER,
            ctypes.byref(_IID_ISHELL_LINK_W),
            ctypes.byref(shell_link),
        )
        if hr != 0 or not shell_link.value:
            return None

        # IUnknown::QueryInterface is vtable[0]
        sl_vtable = ctypes.cast(
            ctypes.cast(shell_link, ctypes.POINTER(ctypes.c_void_p))[0],
            ctypes.POINTER(ctypes.c_void_p),
        )
        qi_proto = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.c_void_p,
            ctypes.POINTER(_GUID),
            ctypes.POINTER(ctypes.c_void_p),
        )
        query_interface = qi_proto(sl_vtable[0])
        hr = query_interface(
            shell_link,
            ctypes.byref(_IID_IPERSIST_FILE),
            ctypes.byref(persist_file),
        )
        if hr != 0 or not persist_file.value:
            return None

        # IPersistFile::Load is vtable[5] (0:QI, 1:AddRef, 2:Release, 3:GetClassID, 4:IsDirty, 5:Load)
        pf_vtable = ctypes.cast(
            ctypes.cast(persist_file, ctypes.POINTER(ctypes.c_void_p))[0],
            ctypes.POINTER(ctypes.c_void_p),
        )
        load_proto = ctypes.WINFUNCTYPE(
            ctypes.c_long, ctypes.c_void_p, wintypes.LPCWSTR, wintypes.DWORD
        )
        pf_load = load_proto(pf_vtable[5])
        hr = pf_load(persist_file, str(lnk_path), _STGM_READ)
        if hr != 0:
            return None

        # IShellLinkW::GetPath is vtable[3]
        get_path_proto = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.c_void_p,
            wintypes.LPWSTR,
            ctypes.c_int,
            ctypes.c_void_p,
            wintypes.DWORD,
        )
        sl_get_path = get_path_proto(sl_vtable[3])
        buf = ctypes.create_unicode_buffer(1024)
        hr = sl_get_path(shell_link, buf, 1024, None, 0)
        if hr == 0 and buf.value:
            expanded = os.path.expandvars(buf.value)
            return Path(expanded)
        return None
    except Exception:
        return None
    finally:
        release_proto = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
        for ptr in (persist_file, shell_link):
            if ptr.value:
                try:
                    vt = ctypes.cast(
                        ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0],
                        ctypes.POINTER(ctypes.c_void_p),
                    )
                    release_proto(vt[2])(ptr)
                except Exception:
                    pass
        ole32.CoUninitialize()


# ---------------------------------------------------------------------------
# Steam .url shortcut resolver (steam://rungameid/<appid>)
# ---------------------------------------------------------------------------


def _get_steam_root() -> Path | None:
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                steam_path, _ = winreg.QueryValueEx(key, "SteamPath")
                p = Path(steam_path)
                if p.exists():
                    return p
        except OSError:
            pass
    default_steam = Path(r"C:\Program Files (x86)\Steam")
    return default_steam if default_steam.exists() else None


def _get_steam_library_folders() -> list[Path]:
    steam_root = _get_steam_root()
    if not steam_root:
        return []
    libraries: list[Path] = [steam_root]
    vdf_path = steam_root / "steamapps" / "libraryfolders.vdf"
    if vdf_path.exists():
        try:
            text = vdf_path.read_text(encoding="utf-8", errors="ignore")
            for match in re.finditer(r'"path"\s+"([^"]+)"', text):
                raw = match.group(1).replace("\\\\", "\\")
                lib = Path(raw)
                if lib.exists() and lib not in libraries:
                    libraries.append(lib)
        except Exception:
            pass
    return libraries


def resolve_steam_url_shortcut(url_path: Path) -> tuple[Path | None, str | None]:
    """Resolve a Steam .url shortcut to the game's install directory and name."""
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read(url_path, encoding="utf-8-sig")
    except Exception:
        try:
            parser.read(url_path, encoding="latin-1")
        except Exception:
            return None, None

    if not parser.has_option("InternetShortcut", "URL"):
        return None, None

    url_val = parser.get("InternetShortcut", "URL").strip()
    m = re.match(r"steam://rungameid/(\d+)", url_val, re.IGNORECASE)
    if not m:
        return None, None

    app_id = m.group(1)
    for lib in _get_steam_library_folders():
        manifest = lib / "steamapps" / f"appmanifest_{app_id}.acf"
        if not manifest.exists():
            continue
        try:
            text = manifest.read_text(encoding="utf-8", errors="ignore")
            dir_match = re.search(r'"installdir"\s+"([^"]+)"', text)
            name_match = re.search(r'"name"\s+"([^"]+)"', text)
            if dir_match:
                game_dir = lib / "steamapps" / "common" / dir_match.group(1)
                game_name = name_match.group(1) if name_match else url_path.stem
                if game_dir.exists():
                    return game_dir, game_name
        except Exception:
            continue
    return None, None


# ---------------------------------------------------------------------------
# Smart game folder .exe scanner & ranker
# ---------------------------------------------------------------------------


def _normalize_tokens(name: str) -> set[str]:
    cleaned = re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()
    return {tok for tok in cleaned.split() if len(tok) >= 3}


def score_executable(exe_path: Path, root_dir: Path, game_hint: str | None = None) -> ExecutableCandidate:
    """Compute a heuristic score indicating how likely exe_path is the main game binary."""
    rel = exe_path.relative_to(root_dir)
    rel_str = str(rel)
    name = exe_path.name
    stem = exe_path.stem
    depth = len(rel.parts) - 1

    try:
        size_bytes = exe_path.stat().st_size
    except OSError:
        size_bytes = 0

    score = 0
    tag = "Executável"
    is_noise = False

    # 1. Unreal Engine shipping binary (very strong signal!)
    if UNREAL_SHIPPING_RE.search(name):
        score += 75
        tag = "Unreal Engine (Jogo Principal)"

    # 2. Noise / helper / redistributable / crash handler check
    if _NOISE_RE.search(name):
        score -= 80
        tag = "Auxiliar / Instalador / Crash"
        is_noise = True
    elif LAUNCHER_RE.search(name) and not UNREAL_SHIPPING_RE.search(name):
        score -= 18
        tag = "Launcher / Config"

    # 3. Folder / game name match bonus
    hint_text = game_hint or root_dir.name
    hint_tokens = _normalize_tokens(hint_text)
    exe_tokens = _normalize_tokens(stem)
    compact_hint = re.sub(r"[^a-z0-9]", "", hint_text.lower())
    compact_stem = re.sub(r"[^a-z0-9]", "", stem.lower())

    if compact_stem and compact_hint and (compact_stem == compact_hint or compact_stem in compact_hint or compact_hint in compact_stem):
        if not is_noise:
            score += 32
    elif hint_tokens and exe_tokens and (hint_tokens & exe_tokens):
        if not is_noise:
            score += 20

    # 4. Path depth & standard binary subdirectory bonuses
    rel_lower = rel_str.lower().replace("/", "\\")
    if depth == 0:
        score += 15
    elif "\\binaries\\win64\\" in f"\\{rel_lower}" or "\\binaries\\wingdk\\" in f"\\{rel_lower}":
        score += 22
    elif any(seg in rel_lower.split("\\")[:-1] for seg in ("bin", "x64", "win64")):
        score += 12
    elif depth >= 4:
        score -= 8

    # 5. File size heuristic (main game binaries are typically larger)
    mb = size_bytes / (1024 * 1024)
    if not is_noise:
        if mb >= 25:
            score += 22
        elif mb >= 5:
            score += 14
        elif mb >= 1:
            score += 6
        elif size_bytes < 150 * 1024:
            score -= 12

    return ExecutableCandidate(
        path=exe_path,
        relative_path=rel_str,
        size_bytes=size_bytes,
        score=score,
        tag=tag,
        recommended=False,
        is_noise=is_noise,
    )


def scan_folder_for_executables(
    folder: Path,
    max_depth: int = 5,
    game_hint: str | None = None,
) -> list[ExecutableCandidate]:
    """Recursively find and rank .exe files inside a game folder."""
    root = Path(folder)
    if not root.is_dir():
        return []

    candidates: list[ExecutableCandidate] = []
    root_parts_len = len(root.parts)

    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        depth = len(current.parts) - root_parts_len

        if depth >= max_depth:
            dirnames[:] = []
        else:
            dirnames[:] = [
                d for d in dirnames if d.lower() not in SKIP_DIR_NAMES and not d.startswith(".")
            ]

        for fname in filenames:
            if not fname.lower().endswith(".exe"):
                continue
            exe_path = current / fname
            candidates.append(score_executable(exe_path, root, game_hint=game_hint))

    candidates.sort(key=lambda c: (c.score, c.size_bytes), reverse=True)

    # Mark top non-noise candidate(s) as recommended
    if candidates:
        top = candidates[0]
        if not top.is_noise and top.score > -10:
            top.recommended = True
            if top.tag == "Executável":
                top.tag = "Recomendado"
    return candidates


def resolve_dropped_paths(paths: list[str | Path]) -> DropResolution:
    """Resolve a list of dropped .exe, .lnk, .url, or folder paths."""
    direct_exes: list[Path] = []
    folders_to_scan: list[tuple[Path, str | None]] = []
    warnings: list[str] = []

    for raw in paths:
        p = Path(raw)
        if not p.exists():
            warnings.append(f"Caminho não encontrado: {p}")
            continue

        if p.is_dir():
            folders_to_scan.append((p, p.name))
            continue

        suffix = p.suffix.lower()
        if suffix == ".exe":
            direct_exes.append(p)
        elif suffix == ".lnk":
            target = resolve_lnk_shortcut(p)
            if target is None:
                warnings.append(f"Não foi possível resolver o atalho: {p.name}")
            elif target.is_dir():
                folders_to_scan.append((target, p.stem))
            elif target.suffix.lower() == ".exe":
                direct_exes.append(target)
            else:
                warnings.append(
                    f"Atalho '{p.name}' aponta para '{target.name}' (não é um .exe)."
                )
        elif suffix == ".url":
            game_dir, game_name = resolve_steam_url_shortcut(p)
            if game_dir is not None:
                folders_to_scan.append((game_dir, game_name))
            else:
                warnings.append(
                    f"Não foi possível localizar a pasta do jogo para o atalho '{p.name}'."
                )
        else:
            warnings.append(
                f"Ignorado '{p.name}': arraste arquivos .exe, atalhos .lnk/.url ou pastas."
            )

    return DropResolution(
        direct_exes=direct_exes,
        folders_to_scan=folders_to_scan,
        warnings=warnings,
    )
