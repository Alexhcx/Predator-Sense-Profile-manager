"""Predator-inspired dark QSS theme for PySide6."""

DARK_STYLESHEET = """
QMainWindow, QDialog {
    background-color: #0b0f16;
    color: #e6edf3;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}

QWidget {
    color: #e6edf3;
}

/* Header bar */
QFrame#HeaderBar {
    background-color: #111824;
    border-bottom: 1px solid #1e2a3a;
}

QLabel#AppTitle {
    font-size: 17px;
    font-weight: 700;
    color: #f0f6fc;
    letter-spacing: 0.4px;
}

QLabel#AppSubtitle {
    font-size: 11px;
    color: #7d8fa3;
}

/* Live / Offline status badge */
QLabel#StatusBadgeLive {
    background-color: rgba(34, 197, 94, 0.16);
    color: #4ade80;
    border: 1px solid rgba(34, 197, 94, 0.45);
    border-radius: 12px;
    padding: 4px 12px;
    font-weight: 600;
    font-size: 12px;
}

QLabel#StatusBadgeOffline {
    background-color: rgba(245, 158, 11, 0.16);
    color: #fbbf24;
    border: 1px solid rgba(245, 158, 11, 0.45);
    border-radius: 12px;
    padding: 4px 12px;
    font-weight: 600;
    font-size: 12px;
}

/* Sidebar */
QFrame#SidebarFrame {
    background-color: #0f1520;
    border-right: 1px solid #1e2a3a;
}

QLabel#SectionHeader {
    font-size: 11px;
    font-weight: 700;
    color: #7d8fa3;
    letter-spacing: 1px;
}

QListWidget#ProfileList {
    background-color: transparent;
    border: none;
    outline: none;
    padding: 4px;
}

QListWidget#ProfileList::item {
    background-color: #151d2b;
    border: 1px solid #1f2b3d;
    border-radius: 8px;
    margin: 4px 2px;
    padding: 0px;
}

QListWidget#ProfileList::item:hover {
    background-color: #1a2436;
    border-color: #2f435e;
}

QListWidget#ProfileList::item:selected {
    background-color: #162a3d;
    border: 1px solid #00d4ff;
}

/* Main panel */
QFrame#ProfileHeaderCard {
    background-color: #121a26;
    border: 1px solid #1e2a3a;
    border-radius: 10px;
}

QLabel#ProfileTitle {
    font-size: 20px;
    font-weight: 700;
    color: #ffffff;
}

QLabel#ProfileMeta {
    font-size: 12px;
    color: #8ba0b8;
}

/* Drop zone */
QFrame#DropZone {
    background-color: #0f1722;
    border: 2px dashed #263950;
    border-radius: 10px;
}

QFrame#DropZone[dragActive="true"] {
    background-color: rgba(0, 212, 255, 0.12);
    border: 2px dashed #00d4ff;
}

QLabel#DropZoneTitle {
    font-size: 13px;
    font-weight: 600;
    color: #c7d6e6;
}

QLabel#DropZoneHint {
    font-size: 11px;
    color: #7d8fa3;
}

/* Apps list */
QListWidget#AppsList {
    background-color: #0f1520;
    border: 1px solid #1e2a3a;
    border-radius: 10px;
    outline: none;
    padding: 6px;
}

QListWidget#AppsList::item {
    background-color: #141c29;
    border: 1px solid #1d293b;
    border-radius: 7px;
    margin: 3px 0px;
    padding: 8px 10px;
}

QListWidget#AppsList::item:hover {
    background-color: #1a2536;
    border-color: #2e415c;
}

QListWidget#AppsList::item:selected {
    background-color: #163044;
    border: 1px solid #00d4ff;
}

/* Buttons */
QPushButton {
    background-color: #1a2434;
    color: #e6edf3;
    border: 1px solid #2a3b52;
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #223047;
    border-color: #3d5678;
}

QPushButton:pressed {
    background-color: #162030;
}

QPushButton:disabled {
    background-color: #131924;
    color: #556375;
    border-color: #1d2633;
}

QPushButton#PrimaryButton {
    background-color: #00a8cc;
    color: #041018;
    border: 1px solid #00d4ff;
    font-weight: 700;
}

QPushButton#PrimaryButton:hover {
    background-color: #1cc9ee;
}

QPushButton#PrimaryButton:pressed {
    background-color: #008ead;
}

QPushButton#DangerButton {
    background-color: rgba(239, 68, 68, 0.14);
    color: #f87171;
    border: 1px solid rgba(239, 68, 68, 0.42);
}

QPushButton#DangerButton:hover {
    background-color: rgba(239, 68, 68, 0.25);
    border-color: #ef4444;
}

QPushButton#DangerButton:disabled {
    background-color: #131924;
    color: #556375;
    border-color: #1d2633;
}

/* Inputs */
QLineEdit {
    background-color: #0f1622;
    color: #e6edf3;
    border: 1px solid #243347;
    border-radius: 7px;
    padding: 7px 10px;
    selection-background-color: #00a8cc;
}

QLineEdit:focus {
    border: 1px solid #00d4ff;
}

/* ComboBox (language selector) */
QComboBox {
    background-color: #1a2434;
    color: #e6edf3;
    border: 1px solid #2a3b52;
    border-radius: 7px;
    padding: 6px 26px 6px 10px;
    font-weight: 600;
    min-width: 128px;
}

QComboBox:hover {
    background-color: #223047;
    border-color: #3d5678;
}

QComboBox:focus {
    border-color: #00d4ff;
}

QComboBox::drop-down {
    border: none;
    width: 22px;
}

QComboBox QAbstractItemView {
    background-color: #151e2c;
    color: #e6edf3;
    border: 1px solid #2a3c54;
    selection-background-color: #1c3a52;
    selection-color: #ffffff;
    outline: none;
    padding: 4px;
}

/* Checkboxes */
QCheckBox {
    spacing: 8px;
    color: #d3e0ee;
    font-weight: 500;
}

QCheckBox::indicator {
    width: 17px;
    height: 17px;
    border-radius: 4px;
    border: 1px solid #3a4f6b;
    background-color: #0f1622;
}

QCheckBox::indicator:checked {
    background-color: #00c4eb;
    border-color: #00d4ff;
}

/* Menus */
QMenu {
    background-color: #151e2c;
    border: 1px solid #2a3c54;
    border-radius: 6px;
    padding: 4px;
}

QMenu::item {
    padding: 6px 20px;
    border-radius: 4px;
}

QMenu::item:selected {
    background-color: #1c3a52;
    color: #ffffff;
}

/* Scrollbars */
QScrollBar:vertical {
    background: #0d121b;
    width: 10px;
    margin: 0px;
    border-radius: 5px;
}

QScrollBar::handle:vertical {
    background: #27364b;
    min-height: 28px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #3a5272;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QStatusBar {
    background-color: #0d131d;
    border-top: 1px solid #1e2a3a;
    color: #8ba0b8;
    font-size: 12px;
}
"""
