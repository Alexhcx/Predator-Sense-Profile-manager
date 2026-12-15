"""Internationalization (PT-BR / EN) catalog and user preference storage."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


LANG_PT_BR = "pt-BR"
LANG_EN = "en"

SUPPORTED_LANGUAGES: list[tuple[str, str]] = [
    (LANG_PT_BR, "Português (PT-BR)"),
    (LANG_EN, "English (EN)"),
]

DEFAULT_SETTINGS_PATH = (
    Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    / "PredatorProfileManager"
    / "settings.json"
)


TRANSLATIONS: dict[str, dict[str, str]] = {
    LANG_PT_BR: {
        # App header & general
        "app_window_title": "PredatorSense Profile Manager",
        "app_brand_title": "PREDATOR PROFILE MANAGER",
        "app_brand_subtitle": "Gerenciador rápido de jogos e apps para perfis do Acer PredatorSense",
        "lang_tooltip": "Selecionar idioma da interface",
        "btn_reconnect": "Reconectar",
        "btn_reconnect_tooltip": "Tenta conectar ao PredatorSense em execução (MQTT ao vivo)",
        "btn_reload": "Recarregar",
        "btn_reload_tooltip": "Recarrega os perfis do PredatorSense",
        "btn_backups": "Backups",
        "btn_backups_tooltip": "Criar ou restaurar backups do config.json",
        "status_connecting": "Conectando...",
        "status_ready": "Pronto.",
        "status_badge_live": "● PredatorSense Ao Vivo (:{port})",
        "status_badge_live_tooltip": "Alterações são aplicadas imediatamente na memória do PredatorSense e gravadas no config.json.",
        "status_badge_offline": "● Modo Offline (JSON)",
        "status_badge_offline_tooltip": "PredatorSense não detectado. Alterações serão gravadas direto no config.json.",
        # Sidebar
        "sidebar_header": "PERFIS DO PREDATORSENSE",
        "sidebar_tip": "Dica: solte .exe, atalhos ou pastas direto em qualquer perfil abaixo.",
        "pill_active": "ATIVO",
        "pill_default": "PADRÃO",
        "profile_app_singular": "{count} app",
        "profile_app_plural": "{count} apps",
        "profile_unlimited_suffix": "  • sem limite!",
        "auto_on": "Auto: ON",
        "auto_off": "Auto: OFF",
        "profile_fallback_name": "Perfil {num}",
        # Main profile panel
        "select_profile_placeholder": "Selecione um perfil",
        "no_profiles_found": "Nenhum perfil encontrado",
        "chk_auto_switch": "Troca automática ativada",
        "chk_auto_switch_tooltip": "Quando ativado, o PredatorSense muda automaticamente para este perfil ao abrir um dos apps listados.",
        "btn_add_exe": "+ Adicionar .exe / .lnk",
        "btn_scan_folder": "Buscar em Pasta de Jogo...",
        "search_apps_placeholder": "Filtrar jogos neste perfil...",
        "drop_zone_title": "⬇  Arraste arquivos .exe, atalhos (.lnk / Steam .url) ou pastas de jogos aqui",
        "drop_zone_hint": "Pastas e atalhos da Steam abrem o scanner inteligente (detecta *-Win64-Shipping.exe automaticamente). Você também pode soltar direto em um perfil na barra lateral.",
        # Apps list & bottom bar
        "conflict_blocked": "⚠ Bloqueado pelo perfil '{profile}' (vem antes na lista)",
        "conflict_shared": "ℹ Também está em '{profile}'",
        "file_missing": "⚠ Arquivo não encontrado no disco",
        "apps_count_zero": "0 aplicativos",
        "apps_count_filtered": "Mostrando {shown} de {total} aplicativo(s)",
        "apps_count_total": "{total} aplicativo(s) neste perfil",
        "apps_count_over_limit": "  (acima do limite de 12 da UI oficial — funciona normalmente!)",
        "btn_move_to_profile": "Mover para perfil ▾",
        "btn_open_folder": "Abrir Pasta",
        "btn_remove_selected": "Remover Selecionados",
        "ctx_move_to_profile": "Mover para perfil",
        "ctx_open_folder": "Abrir pasta no Explorer",
        "ctx_remove_app": "Remover deste perfil",
        # Dialogs & messages
        "dlg_error_load_title": "Erro ao carregar PredatorSense",
        "dlg_error_reload_title": "Erro ao recarregar",
        "dlg_error_save_title": "Erro ao salvar",
        "dlg_error_remove_title": "Erro ao remover",
        "dlg_error_move_title": "Erro ao mover",
        "dlg_error_restore_title": "Erro ao restaurar backup",
        "dlg_error_backup_title": "Erro ao criar backup",
        "dlg_warning_title": "Aviso",
        "dlg_select_files_title": "Selecionar executáveis ou atalhos",
        "dlg_select_files_filter": "Executáveis e Atalhos (*.exe *.lnk *.url);;Todos os arquivos (*.*)",
        "dlg_select_folder_title": "Selecionar pasta do jogo para buscar o executável (.exe)",
        "dlg_conflict_title": "Executável já está em outro perfil",
        "dlg_conflict_item": "• {exe} já está no perfil '{profile}'",
        "dlg_conflict_more": "... e mais {count} conflito(s).",
        "dlg_conflict_body": (
            "Alguns executáveis já estão cadastrados em outro perfil do PredatorSense:\n\n"
            "{items}\n\n"
            "O PredatorSense ativa sempre o PRIMEIRO perfil da lista que der match. "
            "Deseja mover desses perfis para '{target}'?"
        ),
        "dlg_conflict_btn_move": "Mover para este perfil (Recomendado)",
        "dlg_conflict_btn_keep": "Manter nos dois",
        "dlg_conflict_btn_cancel": "Cancelar",
        "dlg_folder_not_found_title": "Pasta não encontrada",
        "dlg_folder_not_found_body": "O caminho não existe:\n{path}",
        "dlg_no_backups_title": "Nenhum backup ainda",
        "dlg_no_backups_body": "Ainda não há backups salvos. Um backup automático é criado antes da primeira alteração.",
        "dlg_backup_title": "Gerenciar Backups",
        "dlg_backup_desc": "Um backup automático é salvo antes de cada alteração. Você também pode criar um backup manual a qualquer momento:",
        "dlg_backup_btn_create": "+ Criar Backup Agora",
        "dlg_backup_btn_restore": "Restaurar Selecionado",
        "dlg_backup_empty": "Nenhum backup salvo ainda. Clique em '+ Criar Backup Agora' para criar o primeiro.",
        "dlg_backup_created": "Backup manual criado: {label}",
        "dlg_backup_tag_manual": "Manual",
        "dlg_backup_tag_auto": "Automático",
        "btn_cancel": "Cancelar",
        "btn_close": "Fechar",
        # Folder scan dialog
        "scan_dlg_title": "Selecionar executável — {name}",
        "scan_dlg_heading": "Executáveis encontrados em: {name}",
        "scan_dlg_sub": "Pasta: {folder}  •  Destino: perfil \"{profile}\"",
        "scan_dlg_filter_placeholder": "Filtrar executáveis por nome ou subpasta...",
        "scan_dlg_show_noise": "Mostrar auxiliares / instaladores / crash",
        "scan_dlg_empty": "Nenhum arquivo .exe encontrado nessa pasta.",
        "scan_dlg_count": "{count} executável(is) selecionado(s)",
        "scan_dlg_btn_add": "Adicionar Selecionados",
        # Status bar messages
        "status_reconnecting": "Tentando conectar ao PredatorSense...",
        "status_offline_notice": "PredatorSense não está rodando em segundo plano — usando modo offline (JSON).",
        "status_reloaded": "Recarregado — {msg}",
        "status_added_part": "{count} adicionado(s) em '{profile}'",
        "status_skipped_part": "{count} já existia(m)",
        "status_warnings_part": "{count} ignorado(s)",
        "status_no_changes": "Nenhuma alteração",
        "status_removed": "{count} aplicativo(s) removido(s)  —  {msg}",
        "status_moved": "{count} aplicativo(s) movido(s) para '{profile}'  —  {msg}",
        # Hardware profile summary
        "op_mode_0": "Silencioso",
        "op_mode_1": "Equilibrado",
        "op_mode_2": "Desempenho",
        "op_mode_3": "Desempenho+",
        "op_mode_4": "Turbo",
        "op_mode_5": "Eco",
        "op_mode_6": "Eco (Bateria)",
        "op_mode_unknown": "Modo {mode}",
        "fan_mode_0": "Auto",
        "fan_mode_1": "Personalizado",
        "fan_mode_2": "Máximo",
        "fan_mode_unknown": "Fan",
        "profile_summary_fmt": "{op_mode} • Fan: {fan_mode}",
        # Scanner tags & drop warnings
        "tag_executable": "Executável",
        "tag_unreal": "Unreal Engine (Jogo Principal)",
        "tag_noise": "Auxiliar / Instalador / Crash",
        "tag_launcher": "Launcher / Config",
        "tag_recommended": "Recomendado",
        "warn_path_not_found": "Caminho não encontrado: {path}",
        "warn_lnk_unresolved": "Não foi possível resolver o atalho: {name}",
        "warn_lnk_not_exe": "Atalho '{name}' aponta para '{target}' (não é um .exe).",
        "warn_steam_unresolved": "Não foi possível localizar a pasta do jogo para o atalho '{name}'.",
        "warn_unsupported_file": "Ignorado '{name}': arraste arquivos .exe, atalhos .lnk/.url ou pastas.",
        # Storage & MQTT sync messages
        "sync_connected_live": "Conectado ao PredatorSense ao vivo (porta {port})",
        "sync_not_detected_offline": "PredatorSense não detectado — modo offline (JSON)",
        "sync_loaded_live": "Sincronizado ao vivo com PredatorSense (porta {port})",
        "sync_fallback_offline": "Fallback offline ({err})",
        "sync_loaded_offline": "Carregado em modo offline (JSON)",
        "sync_saved_live": "Salvo e sincronizado ao vivo (porta {port})",
        "sync_lost_live_saved_json": "Conexão ao vivo perdida ({err}); salvo direto no JSON",
        "sync_saved_offline": "Salvo no config.json (será carregado quando o PredatorSense abrir)",
        "sync_backup_restored_live": "Backup {name} restaurado ao vivo no PredatorSense",
        "sync_backup_restored_offline": "Backup {name} restaurado em modo offline",
        "err_config_not_found": "Arquivo de configuração do PredatorSense não encontrado:\n{path}",
        "err_config_read": "Erro ao ler {path}: {err}",
        "err_scenario_missing": "Estrutura 'Scenario.profiles' não encontrada em config.json.",
        "err_backup_invalid": "Backup inválido: {path} não encontrado.",
        "err_backup_no_scenario": "Backup não contém estrutura 'Scenario.profiles' válida.",
        "err_config_write_missing": "Arquivo não encontrado para gravação: {path}",
        "err_mqtt_not_connected": "Não conectado ao broker MQTT do PredatorSense.",
        "err_mqtt_publish": "Falha ao publicar RPC MQTT (rc={rc}).",
        "err_mqtt_timeout": "Timeout aguardando resposta de {module}.{func}.",
        "err_mqtt_not_impl": "Método não implementado: {module}.{func}",
        "err_mqtt_invalid_scenario": "Resposta inválida de scenario.getScenario().",
    },
    LANG_EN: {
        # App header & general
        "app_window_title": "PredatorSense Profile Manager",
        "app_brand_title": "PREDATOR PROFILE MANAGER",
        "app_brand_subtitle": "Fast game & app manager for Acer PredatorSense profiles",
        "lang_tooltip": "Select interface language",
        "btn_reconnect": "Reconnect",
        "btn_reconnect_tooltip": "Try connecting to a running PredatorSense instance (live MQTT)",
        "btn_reload": "Reload",
        "btn_reload_tooltip": "Reload profiles from PredatorSense",
        "btn_backups": "Backups",
        "btn_backups_tooltip": "Create or restore config.json backups",
        "status_connecting": "Connecting...",
        "status_ready": "Ready.",
        "status_badge_live": "● PredatorSense Live (:{port})",
        "status_badge_live_tooltip": "Changes are applied immediately to PredatorSense memory and saved to config.json.",
        "status_badge_offline": "● Offline Mode (JSON)",
        "status_badge_offline_tooltip": "PredatorSense not detected. Changes will be written directly to config.json.",
        # Sidebar
        "sidebar_header": "PREDATORSENSE PROFILES",
        "sidebar_tip": "Tip: drop .exe files, shortcuts, or folders directly onto any profile below.",
        "pill_active": "ACTIVE",
        "pill_default": "DEFAULT",
        "profile_app_singular": "{count} app",
        "profile_app_plural": "{count} apps",
        "profile_unlimited_suffix": "  • no limit!",
        "auto_on": "Auto: ON",
        "auto_off": "Auto: OFF",
        "profile_fallback_name": "Profile {num}",
        # Main profile panel
        "select_profile_placeholder": "Select a profile",
        "no_profiles_found": "No profiles found",
        "chk_auto_switch": "Auto-switch enabled",
        "chk_auto_switch_tooltip": "When enabled, PredatorSense automatically switches to this profile when one of the listed apps is focused.",
        "btn_add_exe": "+ Add .exe / .lnk",
        "btn_scan_folder": "Scan Game Folder...",
        "search_apps_placeholder": "Filter games in this profile...",
        "drop_zone_title": "⬇  Drop .exe files, shortcuts (.lnk / Steam .url), or game folders here",
        "drop_zone_hint": "Folders and Steam shortcuts open the smart scanner (auto-detects *-Win64-Shipping.exe). You can also drop directly onto any profile in the sidebar.",
        # Apps list & bottom bar
        "conflict_blocked": "⚠ Shadowed by profile '{profile}' (appears earlier in list)",
        "conflict_shared": "ℹ Also in '{profile}'",
        "file_missing": "⚠ File not found on disk",
        "apps_count_zero": "0 apps",
        "apps_count_filtered": "Showing {shown} of {total} app(s)",
        "apps_count_total": "{total} app(s) in this profile",
        "apps_count_over_limit": "  (above official 12-app UI limit — works normally!)",
        "btn_move_to_profile": "Move to profile ▾",
        "btn_open_folder": "Open Folder",
        "btn_remove_selected": "Remove Selected",
        "ctx_move_to_profile": "Move to profile",
        "ctx_open_folder": "Open folder in Explorer",
        "ctx_remove_app": "Remove from this profile",
        # Dialogs & messages
        "dlg_error_load_title": "Failed to load PredatorSense",
        "dlg_error_reload_title": "Failed to reload",
        "dlg_error_save_title": "Failed to save",
        "dlg_error_remove_title": "Failed to remove",
        "dlg_error_move_title": "Failed to move",
        "dlg_error_restore_title": "Failed to restore backup",
        "dlg_error_backup_title": "Failed to create backup",
        "dlg_warning_title": "Notice",
        "dlg_select_files_title": "Select executables or shortcuts",
        "dlg_select_files_filter": "Executables & Shortcuts (*.exe *.lnk *.url);;All files (*.*)",
        "dlg_select_folder_title": "Select game folder to scan for executables (.exe)",
        "dlg_conflict_title": "Executable already in another profile",
        "dlg_conflict_item": "• {exe} is already in profile '{profile}'",
        "dlg_conflict_more": "... and {count} more conflict(s).",
        "dlg_conflict_body": (
            "Some executables are already registered in another PredatorSense profile:\n\n"
            "{items}\n\n"
            "PredatorSense always activates the FIRST matching profile in the list. "
            "Do you want to move them to '{target}'?"
        ),
        "dlg_conflict_btn_move": "Move to this profile (Recommended)",
        "dlg_conflict_btn_keep": "Keep in both",
        "dlg_conflict_btn_cancel": "Cancel",
        "dlg_folder_not_found_title": "Folder not found",
        "dlg_folder_not_found_body": "The path does not exist:\n{path}",
        "dlg_no_backups_title": "No backups yet",
        "dlg_no_backups_body": "No backups have been saved yet. An automatic backup is created before your first change.",
        "dlg_backup_title": "Manage Backups",
        "dlg_backup_desc": "An automatic backup is saved before every change. You can also create a manual backup at any time:",
        "dlg_backup_btn_create": "+ Create Backup Now",
        "dlg_backup_btn_restore": "Restore Selected",
        "dlg_backup_empty": "No backups saved yet. Click '+ Create Backup Now' to create one.",
        "dlg_backup_created": "Manual backup created: {label}",
        "dlg_backup_tag_manual": "Manual",
        "dlg_backup_tag_auto": "Auto",
        "btn_cancel": "Cancel",
        "btn_close": "Close",
        # Folder scan dialog
        "scan_dlg_title": "Select executable — {name}",
        "scan_dlg_heading": "Executables found in: {name}",
        "scan_dlg_sub": "Folder: {folder}  •  Target profile: \"{profile}\"",
        "scan_dlg_filter_placeholder": "Filter executables by name or subfolder...",
        "scan_dlg_show_noise": "Show helpers / installers / crash handlers",
        "scan_dlg_empty": "No .exe files found in this folder.",
        "scan_dlg_count": "{count} executable(s) selected",
        "scan_dlg_btn_add": "Add Selected",
        # Status bar messages
        "status_reconnecting": "Attempting to connect to PredatorSense...",
        "status_offline_notice": "PredatorSense is not running in the background — using offline mode (JSON).",
        "status_reloaded": "Reloaded — {msg}",
        "status_added_part": "{count} added to '{profile}'",
        "status_skipped_part": "{count} already present",
        "status_warnings_part": "{count} skipped",
        "status_no_changes": "No changes",
        "status_removed": "{count} app(s) removed  —  {msg}",
        "status_moved": "{count} app(s) moved to '{profile}'  —  {msg}",
        # Hardware profile summary
        "op_mode_0": "Quiet",
        "op_mode_1": "Balanced",
        "op_mode_2": "Performance",
        "op_mode_3": "Performance+",
        "op_mode_4": "Turbo",
        "op_mode_5": "Eco",
        "op_mode_6": "Eco (Battery)",
        "op_mode_unknown": "Mode {mode}",
        "fan_mode_0": "Auto",
        "fan_mode_1": "Custom",
        "fan_mode_2": "Max",
        "fan_mode_unknown": "Fan",
        "profile_summary_fmt": "{op_mode} • Fan: {fan_mode}",
        # Scanner tags & drop warnings
        "tag_executable": "Executable",
        "tag_unreal": "Unreal Engine (Main Game)",
        "tag_noise": "Helper / Installer / Crash",
        "tag_launcher": "Launcher / Config",
        "tag_recommended": "Recommended",
        "warn_path_not_found": "Path not found: {path}",
        "warn_lnk_unresolved": "Could not resolve shortcut: {name}",
        "warn_lnk_not_exe": "Shortcut '{name}' points to '{target}' (not an .exe).",
        "warn_steam_unresolved": "Could not locate game folder for shortcut '{name}'.",
        "warn_unsupported_file": "Skipped '{name}': drop .exe files, .lnk/.url shortcuts, or folders.",
        # Storage & MQTT sync messages
        "sync_connected_live": "Connected to PredatorSense live (port {port})",
        "sync_not_detected_offline": "PredatorSense not detected — offline mode (JSON)",
        "sync_loaded_live": "Synced live with PredatorSense (port {port})",
        "sync_fallback_offline": "Offline fallback ({err})",
        "sync_loaded_offline": "Loaded in offline mode (JSON)",
        "sync_saved_live": "Saved and synced live (port {port})",
        "sync_lost_live_saved_json": "Live connection lost ({err}); saved directly to JSON",
        "sync_saved_offline": "Saved to config.json (will load next time PredatorSense starts)",
        "sync_backup_restored_live": "Backup {name} restored live in PredatorSense",
        "sync_backup_restored_offline": "Backup {name} restored in offline mode",
        "err_config_not_found": "PredatorSense configuration file not found:\n{path}",
        "err_config_read": "Failed to read {path}: {err}",
        "err_scenario_missing": "'Scenario.profiles' structure not found in config.json.",
        "err_backup_invalid": "Invalid backup: {path} not found.",
        "err_backup_no_scenario": "Backup does not contain a valid 'Scenario.profiles' structure.",
        "err_config_write_missing": "File not found for writing: {path}",
        "err_mqtt_not_connected": "Not connected to PredatorSense MQTT broker.",
        "err_mqtt_publish": "Failed to publish MQTT RPC (rc={rc}).",
        "err_mqtt_timeout": "Timed out waiting for response from {module}.{func}.",
        "err_mqtt_not_impl": "Method not implemented: {module}.{func}",
        "err_mqtt_invalid_scenario": "Invalid response from scenario.getScenario().",
    },
}


_current_language: str = LANG_PT_BR


def get_language() -> str:
    """Return the active language code ('pt-BR' or 'en')."""
    return _current_language


def set_language(lang: str, persist: bool = False, settings_path: Path | None = None) -> str:
    """Set the active language code, optionally persisting it to settings.json."""
    global _current_language
    normalized = LANG_EN if lang.lower().startswith("en") else LANG_PT_BR
    _current_language = normalized
    if persist:
        save_language_preference(normalized, settings_path=settings_path)
    return _current_language


def tr(key: str, **kwargs: Any) -> str:
    """Translate a key in the active language, formatting placeholders if given."""
    table = TRANSLATIONS.get(_current_language, TRANSLATIONS[LANG_PT_BR])
    template = table.get(key) or TRANSLATIONS[LANG_PT_BR].get(key) or key
    if kwargs:
        try:
            return template.format(**kwargs)
        except Exception:
            return template
    return template


def load_language_preference(settings_path: Path | None = None) -> str:
    """Load saved language from settings.json and activate it."""
    path = Path(settings_path or DEFAULT_SETTINGS_PATH)
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            lang = str(data.get("language", LANG_PT_BR))
            return set_language(lang, persist=False)
        except Exception:
            pass
    return set_language(LANG_PT_BR, persist=False)


def save_language_preference(lang: str, settings_path: Path | None = None) -> None:
    """Persist language preference to settings.json."""
    path = Path(settings_path or DEFAULT_SETTINGS_PATH)
    data: dict[str, Any] = {}
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            data = {}
    data["language"] = LANG_EN if lang.lower().startswith("en") else LANG_PT_BR
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
