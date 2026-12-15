"""Main PySide6 window for PredatorSense Profile Manager."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import QFileInfo, QSize, Qt, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QIcon,
    QKeySequence,
    QPixmap,
    QShortcut,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFileIconProvider,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..i18n import SUPPORTED_LANGUAGES, get_language, set_language, tr
from ..models import profile_summary
from ..scanner import resolve_dropped_paths
from ..storage import PredatorSenseStore, PredatorStorageError
from .folder_scan_dialog import FolderScanDialog


def get_asset_path(filename: str) -> Path:
    """Resolve an asset file path both in source tree and inside PyInstaller bundle."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidate = Path(meipass) / "predator_manager" / "assets" / filename
        if candidate.exists():
            return candidate
    return Path(__file__).resolve().parent.parent / "assets" / filename


def _extract_local_paths(mime_data) -> list[str]:
    if not mime_data.hasUrls():
        return []
    paths: list[str] = []
    for url in mime_data.urls():
        if url.isLocalFile():
            local = url.toLocalFile()
            if local:
                paths.append(local)
    return paths


class DropZoneWidget(QFrame):
    """Dedicated drag-and-drop area for .exe, .lnk, .url shortcuts, and game folders."""

    paths_dropped = Signal(list)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setProperty("dragActive", False)
        self.setMinimumHeight(76)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(3)

        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("DropZoneTitle")
        self.title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title_lbl)

        self.hint_lbl = QLabel()
        self.hint_lbl.setObjectName("DropZoneHint")
        self.hint_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_lbl.setWordWrap(True)
        layout.addWidget(self.hint_lbl)

        self.retranslate_ui()

    def retranslate_ui(self) -> None:
        self.title_lbl.setText(tr("drop_zone_title"))
        self.hint_lbl.setText(tr("drop_zone_hint"))

    def _set_drag_active(self, active: bool) -> None:
        if self.property("dragActive") != active:
            self.setProperty("dragActive", active)
            self.style().unpolish(self)
            self.style().polish(self)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if _extract_local_paths(event.mimeData()):
            self._set_drag_active(True)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self._set_drag_active(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self._set_drag_active(False)
        paths = _extract_local_paths(event.mimeData())
        if paths:
            event.acceptProposedAction()
            self.paths_dropped.emit(paths)
        else:
            event.ignore()


class ProfileDropListWidget(QListWidget):
    """Sidebar profile list where each profile item is a direct Drag & Drop target."""

    paths_dropped_on_profile = Signal(int, list)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("ProfileList")
        self.setAcceptDrops(True)
        self.setSpacing(2)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if _extract_local_paths(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if _extract_local_paths(event.mimeData()):
            item = self.itemAt(event.position().toPoint())
            if item is not None:
                self.setCurrentItem(item)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = _extract_local_paths(event.mimeData())
        if not paths:
            event.ignore()
            return
        item = self.itemAt(event.position().toPoint())
        row = self.row(item) if item is not None else self.currentRow()
        if row >= 0:
            self.setCurrentRow(row)
            event.acceptProposedAction()
            self.paths_dropped_on_profile.emit(row, paths)
        else:
            event.ignore()


class AppsDropListWidget(QListWidget):
    """Main apps list that also accepts drag-and-drop directly."""

    paths_dropped = Signal(list)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("AppsList")
        self.setAcceptDrops(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setIconSize(QSize(26, 26))
        self.setSpacing(6)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if _extract_local_paths(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if _extract_local_paths(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = _extract_local_paths(event.mimeData())
        if paths:
            event.acceptProposedAction()
            self.paths_dropped.emit(paths)
        else:
            event.ignore()


class ProfileCardWidget(QWidget):
    """Custom sidebar widget representing a single PredatorSense profile."""

    def __init__(
        self,
        name: str,
        app_count: int,
        enabled: bool,
        is_active: bool,
        is_default_selected: bool,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        top = QHBoxLayout()
        top.setSpacing(6)
        name_lbl = QLabel(name)
        name_lbl.setStyleSheet("font-size: 13px; font-weight: 700; color: #f0f6fc;")
        top.addWidget(name_lbl, 1)

        if is_active:
            active_pill = QLabel(tr("pill_active"))
            active_pill.setStyleSheet(
                "background-color: rgba(0, 212, 255, 0.2); color: #38e8ff; "
                "border: 1px solid rgba(0, 212, 255, 0.5); border-radius: 6px; "
                "padding: 1px 6px; font-size: 10px; font-weight: 700;"
            )
            top.addWidget(active_pill)
        elif is_default_selected:
            sel_pill = QLabel(tr("pill_default"))
            sel_pill.setStyleSheet(
                "background-color: rgba(148, 163, 184, 0.16); color: #cbd5e1; "
                "border-radius: 6px; padding: 1px 6px; font-size: 10px; font-weight: 600;"
            )
            top.addWidget(sel_pill)
        layout.addLayout(top)

        bottom = QHBoxLayout()
        bottom.setSpacing(8)

        count_text = (
            tr("profile_app_singular", count=app_count)
            if app_count == 1
            else tr("profile_app_plural", count=app_count)
        )
        if app_count > 12:
            count_text += tr("profile_unlimited_suffix")
        count_lbl = QLabel(count_text)
        count_lbl.setStyleSheet(
            "font-size: 11px; color: #38e8ff;"
            if app_count > 12
            else "font-size: 11px; color: #8ba0b8;"
        )
        bottom.addWidget(count_lbl, 1)

        auto_lbl = QLabel(tr("auto_on") if enabled else tr("auto_off"))
        auto_lbl.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #4ade80;"
            if enabled
            else "font-size: 11px; font-weight: 600; color: #64748b;"
        )
        bottom.addWidget(auto_lbl)
        layout.addLayout(bottom)


def _format_backup_label(backup_dir: Path) -> str:
    """Format a backup folder name (YYYY-MM-DD_HH-MM-SS_mmm[_manual]) for display."""
    raw = backup_dir.name
    is_manual = raw.endswith("_manual")
    base = raw[: -len("_manual")] if is_manual else raw
    parts = base.split("_")
    if len(parts) >= 2:
        date_part = parts[0]
        time_part = parts[1].replace("-", ":")
        display_ts = f"{date_part}  {time_part}"
    else:
        display_ts = base.replace("_", " ")
    tag = tr("dlg_backup_tag_manual") if is_manual else tr("dlg_backup_tag_auto")
    return f"{display_ts}   •   {tag}"


class BackupRestoreDialog(QDialog):
    """Dialog to create manual backups and browse/restore snapshots."""

    def __init__(self, store: PredatorSenseStore, parent=None) -> None:
        super().__init__(parent)
        self.store = store
        self.setWindowTitle(tr("dlg_backup_title"))
        self.resize(560, 400)
        self.selected_backup: Path | None = None
        self.created_backup_label: str | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        lbl = QLabel(tr("dlg_backup_desc"))
        lbl.setObjectName("ProfileMeta")
        lbl.setWordWrap(True)
        layout.addWidget(lbl)

        self.list_widget = QListWidget()
        self.list_widget.setObjectName("AppsList")
        self.list_widget.setSpacing(6)
        self.list_widget.itemSelectionChanged.connect(self._update_buttons)
        layout.addWidget(self.list_widget, 1)

        self.empty_label = QLabel(tr("dlg_backup_empty"))
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setObjectName("DropZoneHint")
        self.empty_label.setWordWrap(True)
        layout.addWidget(self.empty_label)

        self.feedback_label = QLabel("")
        self.feedback_label.setStyleSheet("color: #4ade80; font-size: 12px; font-weight: 600;")
        self.feedback_label.setVisible(False)
        layout.addWidget(self.feedback_label)

        btns = QHBoxLayout()
        btns.setSpacing(8)

        self.create_btn = QPushButton(tr("dlg_backup_btn_create"))
        self.create_btn.clicked.connect(self._on_create_manual_backup)
        btns.addWidget(self.create_btn)

        btns.addStretch(1)

        close_btn = QPushButton(tr("btn_close"))
        close_btn.clicked.connect(self.reject)
        btns.addWidget(close_btn)

        self.restore_btn = QPushButton(tr("dlg_backup_btn_restore"))
        self.restore_btn.setObjectName("PrimaryButton")
        self.restore_btn.clicked.connect(self._on_restore)
        btns.addWidget(self.restore_btn)
        layout.addLayout(btns)

        self._populate_backups()

    def _populate_backups(self, select_path: Path | None = None) -> None:
        backups = self.store.list_backups()
        self.list_widget.clear()

        select_row = 0 if backups else -1
        for idx, b in enumerate(backups):
            item = QListWidgetItem(_format_backup_label(b))
            item.setData(Qt.ItemDataRole.UserRole, str(b))
            item.setSizeHint(QSize(0, 40))
            self.list_widget.addItem(item)
            if select_path is not None and b == select_path:
                select_row = idx

        has_backups = len(backups) > 0
        self.empty_label.setVisible(not has_backups)
        if select_row >= 0:
            self.list_widget.setCurrentRow(select_row)
        self._update_buttons()

    def _update_buttons(self) -> None:
        self.restore_btn.setEnabled(self.list_widget.currentItem() is not None)

    def _on_create_manual_backup(self) -> None:
        try:
            created = self.store.create_backup(manual=True)
        except PredatorStorageError as exc:
            QMessageBox.critical(self, tr("dlg_error_backup_title"), str(exc))
            return
        if created is not None:
            label = _format_backup_label(created)
            self.created_backup_label = label
            self._populate_backups(select_path=created)
            self.feedback_label.setText(f"✓ {tr('dlg_backup_created', label=label)}")
            self.feedback_label.setVisible(True)

    def _on_restore(self) -> None:
        item = self.list_widget.currentItem()
        if item is not None:
            self.selected_backup = Path(str(item.data(Qt.ItemDataRole.UserRole)))
            self.accept()


class MainWindow(QMainWindow):
    """Primary desktop window for managing PredatorSense profile apps."""

    external_scenario_updated = Signal()

    def __init__(
        self,
        store: PredatorSenseStore | None = None,
        persist_language: bool = True,
    ) -> None:
        super().__init__()
        self.resize(1040, 680)
        self.setMinimumSize(820, 540)

        icon_path = get_asset_path("app_icon.ico")
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self._icon_provider = QFileIconProvider()
        self._current_profile_index: int = -1
        self._persist_language = persist_language

        self.store = store or PredatorSenseStore(
            on_external_scenario_change=self._on_mqtt_external_change
        )
        self.external_scenario_updated.connect(self._refresh_ui_from_store)

        self._build_ui()
        self.retranslate_ui()
        self._setup_shortcuts()
        self._load_initial()

    def _on_mqtt_external_change(self, _scenario: dict[str, Any]) -> None:
        self.external_scenario_updated.emit()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ---- Header Bar ----
        header = QFrame()
        header.setObjectName("HeaderBar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 12, 18, 12)
        header_layout.setSpacing(10)

        brand_icon_path = get_asset_path("app_icon.png")
        if brand_icon_path.exists():
            icon_lbl = QLabel()
            pix = QPixmap(str(brand_icon_path)).scaled(
                36,
                36,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            icon_lbl.setPixmap(pix)
            icon_lbl.setFixedSize(36, 36)
            header_layout.addWidget(icon_lbl)

        brand_col = QVBoxLayout()
        brand_col.setSpacing(1)
        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("AppTitle")
        brand_col.addWidget(self.title_lbl)

        self.sub_lbl = QLabel()
        self.sub_lbl.setObjectName("AppSubtitle")
        brand_col.addWidget(self.sub_lbl)
        header_layout.addLayout(brand_col)

        header_layout.addStretch(1)

        self.status_badge = QLabel()
        self.status_badge.setObjectName("StatusBadgeOffline")
        header_layout.addWidget(self.status_badge)

        self.lang_combo = QComboBox()
        self.lang_combo.setObjectName("LangSelector")
        for code, label in SUPPORTED_LANGUAGES:
            self.lang_combo.addItem(label, code)
        current_idx = self.lang_combo.findData(get_language())
        if current_idx >= 0:
            self.lang_combo.setCurrentIndex(current_idx)
        self.lang_combo.currentIndexChanged.connect(self._on_language_changed)
        header_layout.addWidget(self.lang_combo)

        self.reconnect_btn = QPushButton()
        self.reconnect_btn.clicked.connect(self._on_reconnect)
        header_layout.addWidget(self.reconnect_btn)

        self.reload_btn = QPushButton()
        self.reload_btn.clicked.connect(self._on_reload)
        header_layout.addWidget(self.reload_btn)

        self.backup_btn = QPushButton()
        self.backup_btn.clicked.connect(self._on_open_backups)
        header_layout.addWidget(self.backup_btn)

        outer.addWidget(header)

        # ---- Splitter (Left Sidebar + Right Main Panel) ----
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)

        # Left Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("SidebarFrame")
        sidebar.setMinimumWidth(250)
        sidebar.setMaximumWidth(340)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(12, 14, 12, 12)
        sb_layout.setSpacing(8)

        self.sb_header = QLabel()
        self.sb_header.setObjectName("SectionHeader")
        sb_layout.addWidget(self.sb_header)

        self.sb_tip = QLabel()
        self.sb_tip.setObjectName("DropZoneHint")
        self.sb_tip.setWordWrap(True)
        sb_layout.addWidget(self.sb_tip)

        self.profile_list = ProfileDropListWidget()
        self.profile_list.currentRowChanged.connect(self._on_profile_selected)
        self.profile_list.paths_dropped_on_profile.connect(self._handle_paths_for_profile)
        sb_layout.addWidget(self.profile_list, 1)

        splitter.addWidget(sidebar)

        # Right Main Content
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(18, 16, 18, 14)
        right_layout.setSpacing(12)

        # Profile Header Card
        prof_card = QFrame()
        prof_card.setObjectName("ProfileHeaderCard")
        prof_card_layout = QHBoxLayout(prof_card)
        prof_card_layout.setContentsMargins(16, 12, 16, 12)

        prof_info_col = QVBoxLayout()
        prof_info_col.setSpacing(3)
        self.profile_title_lbl = QLabel()
        self.profile_title_lbl.setObjectName("ProfileTitle")
        prof_info_col.addWidget(self.profile_title_lbl)

        self.profile_meta_lbl = QLabel("")
        self.profile_meta_lbl.setObjectName("ProfileMeta")
        prof_info_col.addWidget(self.profile_meta_lbl)
        prof_card_layout.addLayout(prof_info_col, 1)

        self.enabled_cb = QCheckBox()
        self.enabled_cb.clicked.connect(self._on_toggle_enabled)
        prof_card_layout.addWidget(self.enabled_cb)

        right_layout.addWidget(prof_card)

        # Action toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        self.add_exe_btn = QPushButton()
        self.add_exe_btn.setObjectName("PrimaryButton")
        self.add_exe_btn.clicked.connect(self._on_browse_files)
        toolbar.addWidget(self.add_exe_btn)

        self.scan_folder_btn = QPushButton()
        self.scan_folder_btn.clicked.connect(self._on_browse_folder)
        toolbar.addWidget(self.scan_folder_btn)

        toolbar.addStretch(1)

        self.search_input = QLineEdit()
        self.search_input.setFixedWidth(240)
        self.search_input.textChanged.connect(self._refresh_apps_list)
        toolbar.addWidget(self.search_input)

        right_layout.addLayout(toolbar)

        # Drop Zone
        self.drop_zone = DropZoneWidget()
        self.drop_zone.paths_dropped.connect(self._handle_paths_for_current_profile)
        right_layout.addWidget(self.drop_zone)

        # Apps List
        self.apps_list = AppsDropListWidget()
        self.apps_list.paths_dropped.connect(self._handle_paths_for_current_profile)
        self.apps_list.itemSelectionChanged.connect(self._update_selection_buttons)
        self.apps_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.apps_list.customContextMenuRequested.connect(self._on_apps_context_menu)
        right_layout.addWidget(self.apps_list, 1)

        # Bottom selection actions
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(8)

        self.apps_count_lbl = QLabel()
        self.apps_count_lbl.setObjectName("ProfileMeta")
        bottom_bar.addWidget(self.apps_count_lbl)

        bottom_bar.addStretch(1)

        self.move_btn = QPushButton()
        self.move_btn.setEnabled(False)
        self.move_btn.clicked.connect(self._on_move_button_clicked)
        bottom_bar.addWidget(self.move_btn)

        self.open_dir_btn = QPushButton()
        self.open_dir_btn.setEnabled(False)
        self.open_dir_btn.clicked.connect(self._on_open_selected_folder)
        bottom_bar.addWidget(self.open_dir_btn)

        self.remove_btn = QPushButton()
        self.remove_btn.setObjectName("DangerButton")
        self.remove_btn.setEnabled(False)
        self.remove_btn.clicked.connect(self._on_remove_selected)
        bottom_bar.addWidget(self.remove_btn)

        right_layout.addLayout(bottom_bar)

        splitter.addWidget(right)
        splitter.setSizes([280, 760])
        outer.addWidget(splitter, 1)

        self.statusBar().showMessage(tr("status_ready"))

    def retranslate_ui(self) -> None:
        """Apply active language strings to every static and dynamic UI element."""
        self.setWindowTitle(tr("app_window_title"))
        self.title_lbl.setText(tr("app_brand_title"))
        self.sub_lbl.setText(tr("app_brand_subtitle"))

        self.lang_combo.setToolTip(tr("lang_tooltip"))
        self.reconnect_btn.setText(tr("btn_reconnect"))
        self.reconnect_btn.setToolTip(tr("btn_reconnect_tooltip"))
        self.reload_btn.setText(tr("btn_reload"))
        self.reload_btn.setToolTip(tr("btn_reload_tooltip"))
        self.backup_btn.setText(tr("btn_backups"))
        self.backup_btn.setToolTip(tr("btn_backups_tooltip"))

        self.sb_header.setText(tr("sidebar_header"))
        self.sb_tip.setText(tr("sidebar_tip"))

        self.enabled_cb.setText(tr("chk_auto_switch"))
        self.enabled_cb.setToolTip(tr("chk_auto_switch_tooltip"))
        self.add_exe_btn.setText(tr("btn_add_exe"))
        self.scan_folder_btn.setText(tr("btn_scan_folder"))
        self.search_input.setPlaceholderText(tr("search_apps_placeholder"))
        self.drop_zone.retranslate_ui()

        self.move_btn.setText(tr("btn_move_to_profile"))
        self.open_dir_btn.setText(tr("btn_open_folder"))
        self.remove_btn.setText(tr("btn_remove_selected"))

        if self._current_profile_index < 0:
            self.profile_title_lbl.setText(tr("select_profile_placeholder"))
            self.apps_count_lbl.setText(tr("apps_count_zero"))

        self._update_sync_badge()
        if self.store.profiles:
            self._refresh_ui_from_store()

    def _on_language_changed(self, index: int) -> None:
        lang_code = self.lang_combo.itemData(index)
        if not lang_code:
            return
        set_language(str(lang_code), persist=self._persist_language)
        self.retranslate_ui()
        self.statusBar().showMessage(tr("status_ready"), 3000)

    def _setup_shortcuts(self) -> None:
        del_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Delete), self.apps_list)
        del_shortcut.activated.connect(self._on_remove_selected)

        refresh_shortcut = QShortcut(QKeySequence("F5"), self)
        refresh_shortcut.activated.connect(self._on_reload)

    # ------------------------------------------------------------------
    # Data Loading & UI Sync
    # ------------------------------------------------------------------

    def _load_initial(self) -> None:
        try:
            state = self.store.load(try_live=True)
            self._update_sync_badge()
            self._refresh_ui_from_store()
            self.statusBar().showMessage(state.last_message)
        except PredatorStorageError as exc:
            self._update_sync_badge()
            QMessageBox.critical(self, tr("dlg_error_load_title"), str(exc))

    def _on_reconnect(self) -> None:
        self.statusBar().showMessage(tr("status_reconnecting"))
        connected = self.store.connect_live(timeout=2.5)
        try:
            self.store.load(try_live=False)
        except PredatorStorageError as exc:
            QMessageBox.warning(self, tr("dlg_warning_title"), str(exc))
            return
        self._update_sync_badge()
        self._refresh_ui_from_store()
        if connected:
            self.statusBar().showMessage(self.store.sync_state.last_message, 6000)
        else:
            self.statusBar().showMessage(tr("status_offline_notice"), 6000)

    def _on_reload(self) -> None:
        try:
            state = self.store.load(try_live=not self.store.mqtt.is_connected)
            self._update_sync_badge()
            self._refresh_ui_from_store()
            self.statusBar().showMessage(tr("status_reloaded", msg=state.last_message), 5000)
        except PredatorStorageError as exc:
            QMessageBox.critical(self, tr("dlg_error_reload_title"), str(exc))

    def _update_sync_badge(self) -> None:
        state = self.store.sync_state
        if state.live_connected:
            self.status_badge.setText(tr("status_badge_live", port=state.mqtt_port))
            self.status_badge.setObjectName("StatusBadgeLive")
            self.status_badge.setToolTip(tr("status_badge_live_tooltip"))
            self.reconnect_btn.setVisible(False)
        else:
            self.status_badge.setText(tr("status_badge_offline"))
            self.status_badge.setObjectName("StatusBadgeOffline")
            self.status_badge.setToolTip(tr("status_badge_offline_tooltip"))
            self.reconnect_btn.setVisible(True)

        self.status_badge.style().unpolish(self.status_badge)
        self.status_badge.style().polish(self.status_badge)

    def _refresh_ui_from_store(self) -> None:
        profiles = self.store.profiles
        prev_row = self._current_profile_index

        self.profile_list.blockSignals(True)
        self.profile_list.clear()

        active_idx = self.store.scenario.get("active", -1)
        select_idx = self.store.scenario.get("select", -1)

        for idx, prof in enumerate(profiles):
            item = QListWidgetItem()
            item.setSizeHint(QSize(220, 62))
            self.profile_list.addItem(item)

            card = ProfileCardWidget(
                name=str(prof.get("name", tr("profile_fallback_name", num=idx + 1))),
                app_count=len(prof.get("appNames", [])),
                enabled=bool(prof.get("enabled", True)),
                is_active=(idx == active_idx),
                is_default_selected=(idx == select_idx),
            )
            self.profile_list.setItemWidget(item, card)

        self.profile_list.blockSignals(False)

        if not profiles:
            self._current_profile_index = -1
            self.profile_title_lbl.setText(tr("no_profiles_found"))
            self.profile_meta_lbl.setText("")
            self.apps_list.clear()
            return

        if 0 <= prev_row < len(profiles):
            target_row = prev_row
        elif 0 <= active_idx < len(profiles):
            target_row = active_idx
        else:
            target_row = 0

        self.profile_list.setCurrentRow(target_row)
        self._on_profile_selected(target_row)

    def _on_profile_selected(self, row: int) -> None:
        profiles = self.store.profiles
        if row < 0 or row >= len(profiles):
            self._current_profile_index = -1
            return

        self._current_profile_index = row
        prof = profiles[row]
        name = str(prof.get("name", tr("profile_fallback_name", num=row + 1)))
        self.profile_title_lbl.setText(name)
        self.profile_meta_lbl.setText(profile_summary(prof))

        self.enabled_cb.blockSignals(True)
        self.enabled_cb.setChecked(bool(prof.get("enabled", True)))
        self.enabled_cb.blockSignals(False)

        self._refresh_apps_list()

    def _refresh_apps_list(self) -> None:
        self.apps_list.clear()
        if self._current_profile_index < 0 or self._current_profile_index >= len(self.store.profiles):
            self.apps_count_lbl.setText(tr("apps_count_zero"))
            self._update_selection_buttons()
            return

        prof = self.store.profiles[self._current_profile_index]
        app_names: list[str] = prof.get("appNames", [])
        query = self.search_input.text().strip().lower()

        shown = 0
        for exe_path in app_names:
            p = Path(exe_path)
            if query and query not in exe_path.lower():
                continue

            warnings: list[str] = []
            conflicts = self.store.get_conflicts(self._current_profile_index, exe_path)
            if conflicts:
                blocking = [c for c in conflicts if c.blocks_current]
                if blocking:
                    warnings.append(
                        tr("conflict_blocked", profile=blocking[0].other_profile_name)
                    )
                else:
                    warnings.append(
                        tr("conflict_shared", profile=conflicts[0].other_profile_name)
                    )

            exists = p.exists()
            if not exists:
                warnings.append(tr("file_missing"))

            line1 = p.name
            line2 = exe_path
            if warnings:
                line2 += "\n" + "   |   ".join(warnings)

            item = QListWidgetItem(f"{line1}\n{line2}")
            item.setData(Qt.ItemDataRole.UserRole, exe_path)
            if exists:
                item.setIcon(self._icon_provider.icon(QFileInfo(str(p))))
            else:
                item.setForeground(QColor("#f59e0b"))

            self.apps_list.addItem(item)
            shown += 1

        total = len(app_names)
        if query:
            self.apps_count_lbl.setText(
                tr("apps_count_filtered", shown=shown, total=total)
            )
        else:
            extra = tr("apps_count_over_limit") if total > 12 else ""
            self.apps_count_lbl.setText(
                tr("apps_count_total", total=total) + extra
            )

        self._update_selection_buttons()

    def _update_selection_buttons(self) -> None:
        selected = self.apps_list.selectedItems()
        has_sel = len(selected) > 0
        self.remove_btn.setEnabled(has_sel)
        self.move_btn.setEnabled(has_sel and len(self.store.profiles) > 1)
        self.open_dir_btn.setEnabled(len(selected) == 1)

    # ------------------------------------------------------------------
    # User Actions
    # ------------------------------------------------------------------

    def _on_toggle_enabled(self, checked: bool) -> None:
        if self._current_profile_index < 0:
            return
        try:
            state = self.store.set_profile_enabled(self._current_profile_index, checked)
            self._update_sync_badge()
            self._refresh_ui_from_store()
            self.statusBar().showMessage(state.last_message, 5000)
        except PredatorStorageError as exc:
            QMessageBox.critical(self, tr("dlg_error_save_title"), str(exc))

    def _on_browse_files(self) -> None:
        if self._current_profile_index < 0:
            return
        files, _ = QFileDialog.getOpenFileNames(
            self,
            tr("dlg_select_files_title"),
            "",
            tr("dlg_select_files_filter"),
        )
        if files:
            self._handle_paths_for_profile(self._current_profile_index, files)

    def _on_browse_folder(self) -> None:
        if self._current_profile_index < 0:
            return
        folder = QFileDialog.getExistingDirectory(
            self,
            tr("dlg_select_folder_title"),
            "",
        )
        if folder:
            self._handle_paths_for_profile(self._current_profile_index, [folder])

    def _handle_paths_for_current_profile(self, paths: list[str]) -> None:
        if self._current_profile_index >= 0:
            self._handle_paths_for_profile(self._current_profile_index, paths)

    def _handle_paths_for_profile(self, profile_index: int, raw_paths: list[str]) -> None:
        if profile_index < 0 or profile_index >= len(self.store.profiles):
            return

        prof_name = str(
            self.store.profiles[profile_index].get(
                "name", tr("profile_fallback_name", num=profile_index + 1)
            )
        )
        res = resolve_dropped_paths(raw_paths)

        collected_exes: list[str] = [str(p) for p in res.direct_exes]

        # Open smart scanner dialog for each dropped folder / Steam .url shortcut
        for folder, game_hint in res.folders_to_scan:
            dlg = FolderScanDialog(
                folder, profile_name=prof_name, game_hint=game_hint, parent=self
            )
            if dlg.exec() == QDialog.DialogCode.Accepted:
                for selected_exe in dlg.selected_executables():
                    collected_exes.append(str(selected_exe))

        if res.warnings and not collected_exes:
            QMessageBox.information(self, tr("dlg_warning_title"), "\n".join(res.warnings))
            return

        if not collected_exes:
            return

        # Check cross-profile conflicts before adding
        remove_from_others = False
        all_conflicts = []
        for exe in collected_exes:
            all_conflicts.extend(self.store.get_conflicts(profile_index, exe))

        if all_conflicts:
            lines = [
                tr("dlg_conflict_item", exe=c.exe_name, profile=c.other_profile_name)
                for c in all_conflicts[:8]
            ]
            if len(all_conflicts) > 8:
                lines.append(tr("dlg_conflict_more", count=len(all_conflicts) - 8))

            box = QMessageBox(self)
            box.setWindowTitle(tr("dlg_conflict_title"))
            box.setIcon(QMessageBox.Icon.Question)
            box.setText(
                tr("dlg_conflict_body", items="\n".join(lines), target=prof_name)
            )
            btn_move = box.addButton(
                tr("dlg_conflict_btn_move"), QMessageBox.ButtonRole.AcceptRole
            )
            btn_keep = box.addButton(
                tr("dlg_conflict_btn_keep"), QMessageBox.ButtonRole.ActionRole
            )
            btn_cancel = box.addButton(
                tr("dlg_conflict_btn_cancel"), QMessageBox.ButtonRole.RejectRole
            )
            box.setDefaultButton(btn_move)
            box.exec()

            clicked = box.clickedButton()
            if clicked == btn_cancel:
                return
            remove_from_others = clicked == btn_move

        try:
            added, skipped = self.store.add_apps_to_profile(
                profile_index,
                collected_exes,
                remove_from_other_profiles=remove_from_others,
            )
        except PredatorStorageError as exc:
            QMessageBox.critical(self, tr("dlg_error_save_title"), str(exc))
            return

        self._update_sync_badge()
        self._current_profile_index = profile_index
        self._refresh_ui_from_store()

        msg_parts: list[str] = []
        if added:
            msg_parts.append(
                tr("status_added_part", count=len(added), profile=prof_name)
            )
        if skipped:
            msg_parts.append(tr("status_skipped_part", count=len(skipped)))
        if res.warnings:
            msg_parts.append(tr("status_warnings_part", count=len(res.warnings)))
        summary = ", ".join(msg_parts) if msg_parts else tr("status_no_changes")
        self.statusBar().showMessage(
            f"{summary}  —  {self.store.sync_state.last_message}", 7000
        )

    def _selected_exe_paths(self) -> list[str]:
        return [
            str(item.data(Qt.ItemDataRole.UserRole))
            for item in self.apps_list.selectedItems()
            if item.data(Qt.ItemDataRole.UserRole)
        ]

    def _on_remove_selected(self) -> None:
        if self._current_profile_index < 0:
            return
        paths = self._selected_exe_paths()
        if not paths:
            return
        try:
            removed = self.store.remove_apps_from_profile(self._current_profile_index, paths)
            self._update_sync_badge()
            self._refresh_ui_from_store()
            self.statusBar().showMessage(
                tr(
                    "status_removed",
                    count=removed,
                    msg=self.store.sync_state.last_message,
                ),
                6000,
            )
        except PredatorStorageError as exc:
            QMessageBox.critical(self, tr("dlg_error_remove_title"), str(exc))

    def _move_selected_to(self, target_index: int) -> None:
        if self._current_profile_index < 0:
            return
        paths = self._selected_exe_paths()
        if not paths:
            return
        target_name = str(
            self.store.profiles[target_index].get(
                "name", tr("profile_fallback_name", num=target_index + 1)
            )
        )
        try:
            moved = self.store.move_apps(self._current_profile_index, target_index, paths)
            self._update_sync_badge()
            self._refresh_ui_from_store()
            self.statusBar().showMessage(
                tr(
                    "status_moved",
                    count=moved,
                    profile=target_name,
                    msg=self.store.sync_state.last_message,
                ),
                6000,
            )
        except PredatorStorageError as exc:
            QMessageBox.critical(self, tr("dlg_error_move_title"), str(exc))

    def _build_move_menu(self) -> QMenu:
        menu = QMenu(self)
        for idx, prof in enumerate(self.store.profiles):
            if idx == self._current_profile_index:
                continue
            name = str(prof.get("name", tr("profile_fallback_name", num=idx + 1)))
            action = QAction(name, menu)
            action.triggered.connect(
                lambda _checked=False, target=idx: self._move_selected_to(target)
            )
            menu.addAction(action)
        return menu

    def _on_move_button_clicked(self) -> None:
        menu = self._build_move_menu()
        menu.exec(self.move_btn.mapToGlobal(self.move_btn.rect().bottomLeft()))

    def _on_open_selected_folder(self) -> None:
        paths = self._selected_exe_paths()
        if not paths:
            return
        p = Path(paths[0])
        if p.exists():
            subprocess.Popen(["explorer", f"/select,{p}"])
        elif p.parent.exists():
            os.startfile(str(p.parent))
        else:
            QMessageBox.information(
                self,
                tr("dlg_folder_not_found_title"),
                tr("dlg_folder_not_found_body", path=p),
            )

    def _on_apps_context_menu(self, pos) -> None:
        item = self.apps_list.itemAt(pos)
        if item is None:
            return
        if not item.isSelected():
            self.apps_list.clearSelection()
            item.setSelected(True)

        menu = QMenu(self)
        if len(self.store.profiles) > 1:
            move_sub = menu.addMenu(tr("ctx_move_to_profile"))
            for idx, prof in enumerate(self.store.profiles):
                if idx == self._current_profile_index:
                    continue
                name = str(prof.get("name", tr("profile_fallback_name", num=idx + 1)))
                act = QAction(name, move_sub)
                act.triggered.connect(
                    lambda _c=False, target=idx: self._move_selected_to(target)
                )
                move_sub.addAction(act)

        if len(self.apps_list.selectedItems()) == 1:
            open_act = QAction(tr("ctx_open_folder"), menu)
            open_act.triggered.connect(self._on_open_selected_folder)
            menu.addAction(open_act)

        menu.addSeparator()
        rem_act = QAction(tr("ctx_remove_app"), menu)
        rem_act.triggered.connect(self._on_remove_selected)
        menu.addAction(rem_act)

        menu.exec(self.apps_list.viewport().mapToGlobal(pos))

    def _on_open_backups(self) -> None:
        dlg = BackupRestoreDialog(self.store, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.selected_backup is not None:
            try:
                state = self.store.restore_backup(dlg.selected_backup)
                self._update_sync_badge()
                self._refresh_ui_from_store()
                self.statusBar().showMessage(state.last_message, 7000)
            except PredatorStorageError as exc:
                QMessageBox.critical(self, tr("dlg_error_restore_title"), str(exc))
        elif dlg.created_backup_label:
            self.statusBar().showMessage(
                tr("dlg_backup_created", label=dlg.created_backup_label), 6000
            )

    def closeEvent(self, event) -> None:
        self.store.disconnect()
        super().closeEvent(event)
