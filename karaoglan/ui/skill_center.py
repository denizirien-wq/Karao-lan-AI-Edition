from __future__ import annotations

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QMessageBox, QPushButton, QPlainTextEdit, QVBoxLayout,
)

from karaoglan.skills import delete_skill, load_skills, save_skill, skills_dir


class SkillCenterDialog(QDialog):
    """Create and manage local prompt skills."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Karaoğlan • Eklenti ve Beceri Merkezi")
        self.resize(760, 650)
        self.items = load_skills()
        self.selected_id: str | None = None

        root = QVBoxLayout(self)
        root.addWidget(QLabel(
            "Beceriler, eşleşen isteklerde Karaoğlan'a ek talimat verir. Python kodu çalıştırmaz; "
            "yeni bilgisayar araçları eklemek için tasarlanmamıştır."
        ))

        path_row = QHBoxLayout()
        path_row.addWidget(QLabel("Beceri klasörü:"))
        self.path_label = QLabel(str(skills_dir()))
        self.path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        path_row.addWidget(self.path_label, 1)
        open_folder = QPushButton("Klasörü aç")
        open_folder.clicked.connect(self.open_folder)
        path_row.addWidget(open_folder)
        root.addLayout(path_row)

        self.list = QListWidget()
        root.addWidget(self.list, 1)
        self.name = QLineEdit(placeholderText="Beceri adı")
        self.triggers = QLineEdit(placeholderText="Tetikleyici ifadeler, virgülle ayır (ör. toplantı özeti, notları düzenle)")
        self.instructions = QPlainTextEdit()
        self.instructions.setPlaceholderText("Bu isteklerde Karaoğlan'ın izleyeceği yönergeler")
        self.enabled = QCheckBox("Etkin")
        self.enabled.setChecked(True)
        root.addWidget(self.name)
        root.addWidget(self.triggers)
        root.addWidget(self.instructions)
        root.addWidget(self.enabled)

        buttons = QHBoxLayout()
        self.new_button = QPushButton("＋ Yeni beceri")
        self.save_button = QPushButton("Kaydet")
        self.delete_button = QPushButton("− Seçileni sil")
        close_button = QPushButton("Kapat")
        for button in (self.new_button, self.save_button, self.delete_button, close_button):
            buttons.addWidget(button)
        root.addLayout(buttons)

        self.new_button.clicked.connect(self.new_skill)
        self.save_button.clicked.connect(self.save_current)
        self.delete_button.clicked.connect(self.delete_current)
        close_button.clicked.connect(self.accept)
        self.list.currentRowChanged.connect(self.load_selected)
        self.refresh()

    def refresh(self, select_id: str | None = None) -> None:
        self.items = load_skills()
        self.list.clear()
        selected_row = -1
        for row, item in enumerate(self.items):
            state = "Etkin" if item["enabled"] else "Kapalı"
            self.list.addItem(f"{item['name']} • {state} — {', '.join(item['triggers'])}")
            if item["id"] == select_id:
                selected_row = row
        if selected_row >= 0:
            self.list.setCurrentRow(selected_row)

    def new_skill(self) -> None:
        self.selected_id = None
        self.list.clearSelection()
        self.name.clear()
        self.triggers.clear()
        self.instructions.clear()
        self.enabled.setChecked(True)
        self.name.setFocus()

    def save_current(self) -> None:
        triggers = [part.strip() for part in self.triggers.text().split(",") if part.strip()]
        try:
            skill_id = save_skill(
                self.name.text(),
                triggers,
                self.instructions.toPlainText(),
                self.enabled.isChecked(),
                self.selected_id,
            )
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Beceri kaydedilemedi", str(exc))
            return
        self.selected_id = skill_id
        self.refresh(skill_id)

    def delete_current(self) -> None:
        if not self.selected_id:
            return
        answer = QMessageBox.question(
            self, "Beceriyi sil", "Seçili beceriyi kalıcı olarak silmek istiyor musun?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        delete_skill(self.selected_id)
        self.new_skill()
        self.refresh()

    def load_selected(self, row: int) -> None:
        if row < 0 or row >= len(self.items):
            self.selected_id = None
            return
        item = self.items[row]
        self.selected_id = item["id"]
        self.name.setText(item["name"])
        self.triggers.setText(", ".join(item["triggers"]))
        self.instructions.setPlainText(item["instructions"])
        self.enabled.setChecked(item["enabled"])

    def open_folder(self) -> None:
        path = skills_dir()
        path.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
