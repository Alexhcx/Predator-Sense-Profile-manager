"""Dialog for selecting ranked .exe files found inside a game folder."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QFileInfo, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileIconProvider,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)

from ..scanner import ExecutableCandidate, scan_folder_for_executables


class FolderScanDialog(QDialog):
    """Displays ranked .exe candidates discovered in a game directory."""

    def __init__(
        self,
        folder: Path,
        profile_name: str,
        game_hint: str | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.folder = Path(folder)
        self.profile_name = profile_name
        self.game_hint = game_hint
        self._icon_provider = QFileIconProvider()

        self.setWindowTitle(f"Selecionar executável — {game_hint or self.folder.name}")
        self.resize(700, 480)

        self._candidates: list[ExecutableCandidate] = scan_folder_for_executables(
            self.folder, game_hint=self.game_hint
        )
        self._selected_paths: list[Path] = []
        self._checked_set: set[str] = {
            str(c.path).lower() for c in self._candidates if c.recommended
        }

        self._build_ui()
        self._populate_list()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        title = QLabel(f"Executáveis encontrados em: {self.folder.name}")
        title.setObjectName("AppTitle")
        layout.addWidget(title)

        sub = QLabel(
            f"Pasta: {self.folder}  •  Destino: perfil \"{self.profile_name}\""
        )
        sub.setObjectName("ProfileMeta")
        sub.setWordWrap(True)
        layout.addWidget(sub)

        # Filter row
        filter_row = QHBoxLayout()
        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("Filtrar executáveis por nome ou subpasta...")
        self.filter_input.textChanged.connect(self._populate_list)
        filter_row.addWidget(self.filter_input, 1)

        has_non_noise = any(not c.is_noise for c in self._candidates)
        self.show_noise_cb = QCheckBox("Mostrar auxiliares / instaladores / crash")
        self.show_noise_cb.setChecked(not has_non_noise)
        self.show_noise_cb.toggled.connect(self._populate_list)
        filter_row.addWidget(self.show_noise_cb)
        layout.addLayout(filter_row)

        # Candidate list
        self.list_widget = QListWidget()
        self.list_widget.setObjectName("AppsList")
        self.list_widget.setSpacing(6)
        self.list_widget.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.list_widget, 1)

        self.empty_label = QLabel(
            "Nenhum arquivo .exe encontrado nessa pasta."
        )
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setObjectName("DropZoneHint")
        self.empty_label.setVisible(len(self._candidates) == 0)
        layout.addWidget(self.empty_label)

        # Footer buttons
        footer = QHBoxLayout()
        self.count_label = QLabel("")
        self.count_label.setObjectName("ProfileMeta")
        footer.addWidget(self.count_label)
        footer.addStretch(1)

        cancel_btn = QPushButton("Cancelar")
        cancel_btn.clicked.connect(self.reject)
        footer.addWidget(cancel_btn)

        self.add_btn = QPushButton("Adicionar Selecionados")
        self.add_btn.setObjectName("PrimaryButton")
        self.add_btn.setDefault(True)
        self.add_btn.clicked.connect(self._accept_selected)
        footer.addWidget(self.add_btn)

        layout.addLayout(footer)

    def _populate_list(self) -> None:
        self.list_widget.blockSignals(True)
        self.list_widget.clear()

        query = self.filter_input.text().strip().lower()
        show_noise = self.show_noise_cb.isChecked()

        visible_count = 0
        for cand in self._candidates:
            if cand.is_noise and not show_noise:
                continue
            if query and query not in cand.relative_path.lower():
                continue

            prefix = "★ " if cand.recommended else ""
            text = (
                f"{prefix}{cand.path.name}   [{cand.tag} • {cand.size_label}]\n"
                f"{cand.relative_path}"
            )
            item = QListWidgetItem(text)
            item.setFlags(
                item.flags()
                | Qt.ItemFlag.ItemIsUserCheckable
                | Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsEnabled
            )
            is_checked = str(cand.path).lower() in self._checked_set
            item.setCheckState(
                Qt.CheckState.Checked if is_checked else Qt.CheckState.Unchecked
            )
            item.setData(Qt.ItemDataRole.UserRole, str(cand.path))
            item.setIcon(self._icon_provider.icon(QFileInfo(str(cand.path))))
            self.list_widget.addItem(item)
            visible_count += 1

        self.list_widget.blockSignals(False)
        self.empty_label.setVisible(visible_count == 0)
        self._update_count_label()

    def _on_item_changed(self, item: QListWidgetItem) -> None:
        path_str = str(item.data(Qt.ItemDataRole.UserRole) or "").lower()
        if not path_str:
            return
        if item.checkState() == Qt.CheckState.Checked:
            self._checked_set.add(path_str)
        else:
            self._checked_set.discard(path_str)
        self._update_count_label()

    def _update_count_label(self) -> None:
        n = len(self._checked_set)
        self.count_label.setText(f"{n} executável(is) selecionado(s)")
        self.add_btn.setEnabled(n > 0)

    def _accept_selected(self) -> None:
        self._selected_paths = [
            c.path for c in self._candidates if str(c.path).lower() in self._checked_set
        ]
        self.accept()

    def selected_executables(self) -> list[Path]:
        return list(self._selected_paths)
