# PredatorSense Profile Manager

A lightweight Windows desktop utility for adding, organizing, and managing games and applications inside **Acer PredatorSense** profiles — without the slow workflow and limitations of the official UI.

## Features

- **Live synchronization (no PredatorSense restart required):** Connects directly to PredatorSense's local MQTT-over-WebSocket broker (`wss://localhost:15150/mqtt`) using its internal `DDSC` RPC API (`scenario.getScenario`, `scenario.setScenario`, `scenario.saveScenario`, `appCenter.setUserApps`). Changes take effect in memory immediately and sync with the PredatorSense UI.
- **Safe offline mode:** When PredatorSense is not running, reads and writes `C:\ProgramData\OEM\PredatorSense\ProfilePool\config.json` and `UserAppInfo.json` directly using atomic file writes.
- **Automatic & manual backups:** Automatically creates timestamped snapshots in `%LOCALAPPDATA%\PredatorProfileManager\backups\` before every change, and includes a **+ Create Backup Now** button and one-click restore inside the **Backups** dialog.
- **Full Drag & Drop support:**
  - Drop `.exe` files, Windows shortcuts (`.lnk`), Steam shortcuts (`.url`), or entire **game folders** into the main drop zone or directly onto any profile card in the sidebar.
- **Smart game folder `.exe` scanner:**
  - Recursively scans dropped or selected game directories, automatically ranking primary game binaries (such as Unreal Engine `*-Win64-Shipping.exe`) to the top while filtering out installers, redistributables, and crash handlers.
- **Cross-profile conflict detection:**
  - PredatorSense activates the **first** matching profile in its list. The manager detects when an executable is already assigned to another profile and offers to move it cleanly in one click.
- **No 12-app UI limit:**
  - While the official PredatorSense UI caps each profile at 12 apps, its background process monitor has no limit — you can assign as many games/apps as you want.
- **Bilingual interface (`EN` / `PT-BR`):**
  - Switch between **English (EN)** and **Português (PT-BR)** live from the top bar; your preference is saved in `%LOCALAPPDATA%\PredatorProfileManager\settings.json`.

## Requirements

- Windows 10 / 11 with **Acer PredatorSense** (v5.x Electron/UWP edition)
- Python 3.10+ (only required when running from source or building the `.exe`)

## Running from Source

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Or double-click `Executar.bat` to launch without a console window.

## Building a Standalone `.exe`

```powershell
.\build_exe.ps1
```

This bundles the application and its custom icon into a single portable executable at:

```
dist\PredatorProfileManager.exe
```

## Running Unit Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Project Structure

```text
├── main.py                              # Application entry point
├── build_exe.ps1                        # PyInstaller one-file build script
├── requirements.txt                     # Python dependencies (PySide6-Essentials, paho-mqtt)
├── predator_manager/
│   ├── i18n.py                          # EN / PT-BR translations & preference persistence
│   ├── models.py                        # Profile helpers & cross-profile conflict detection
│   ├── mqtt_client.py                   # Live MQTT-over-WSS DDSC RPC client
│   ├── storage.py                       # Hybrid live/offline store & backup manager
│   ├── scanner.py                       # .lnk / Steam .url resolver & smart .exe ranker
│   ├── assets/                          # Application icons (.ico / .png)
│   └── ui/
│       ├── main_window.py               # Main PySide6 window, drag-and-drop & backups dialog
│       ├── folder_scan_dialog.py        # Ranked executable picker for game folders
│       └── theme.py                     # Predator-inspired dark QSS theme
└── tests/
    └── test_core.py                     # Unit tests
```

## License

This project is licensed under the **GNU General Public License v3.0 (GPL-3.0)**. See [LICENSE](LICENSE) for full details.
