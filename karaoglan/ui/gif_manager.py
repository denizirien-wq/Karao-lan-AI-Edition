from __future__ import annotations

import shutil
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QVBoxLayout, QWidget,
)

from karaoglan.config import default_dir

EMOTIONS = (
    ("idle", "Hazır"),
    ("listening", "Dinliyor"),
    ("thinking", "Düşünüyor"),
    ("speaking", "Konuşuyor"),
    ("happy", "Mutlu"),
    ("laughing", "Gülüyor"),
    ("sad", "Üzgün"),
    ("crying", "Ağlıyor"),
    ("embarrassed", "Utanıyor"),
    ("surprised", "Şaşırıyor"),
)
CHARACTERS = (("hancock", "Hancock"), ("benyamin", "Benyamin"))


def gif_directory() -> Path:
    return default_dir() / "character_gifs"


def gif_path(character: str, emotion: str) -> Path:
    if character not in {name for name, _ in CHARACTERS}:
        raise ValueError("Karakter geçersiz.")
    if emotion not in {name for name, _ in EMOTIONS}:
        raise ValueError("Duygu geçersiz.")
    return gif_directory() / f"{character}_{emotion}.gif"


class GifManagerDialog(QDialog):
    """Assign one user-provided animated GIF to each character emotion."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Karaoğlan • Karakter GIF'leri")
        self.resize(680, 620)

        root = QVBoxLayout(self)
        root.addWidget(QLabel(
            "Her karakter ve durum için GIF seç. GIF yoksa avatar sabit portresini kullanır. "
            "Duygu GIF'leri yanıt metnine göre seçilir."
        ))

        selector = QHBoxLayout()
        selector.addWidget(QLabel("Karakter:"))
        self.character = QComboBox()
        for key, label in CHARACTERS:
            self.character.addItem(label, key)
        selector.addWidget(self.character)
        selector.addStretch(1)
        root.addLayout(selector)

        self.rows = QVBoxLayout()
        root.addLayout(self.rows)
        root.addStretch(1)

        close = QPushButton("Kapat")
        close.clicked.connect(self.accept)
        root.addWidget(close)
        self.character.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def refresh(self, *_args) -> None:
        while self.rows.count():
            item = self.rows.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        character = self.character.currentData()
        for emotion, label in EMOTIONS:
            path = gif_path(character, emotion)
            row_widget = QWidget(self)
            row = QHBoxLayout(row_widget)
            row.setContentsMargins(0, 2, 0, 2)
            row.addWidget(QLabel(label), 1)
            status = QLabel(path.name if path.is_file() else "GIF eklenmedi")
            status.setMinimumWidth(180)
            row.addWidget(status)
            choose = QPushButton("GIF seç")
            choose.clicked.connect(lambda _checked=False, e=emotion: self.choose_gif(e))
            row.addWidget(choose)
            remove = QPushButton("Kaldır")
            remove.setEnabled(path.is_file())
            remove.clicked.connect(lambda _checked=False, e=emotion: self.remove_gif(e))
            row.addWidget(remove)
            self.rows.addWidget(row_widget)

        self.path_label = QLabel(f"GIF klasörü: {gif_directory()}")
        self.path_label.setTextInteractionFlags(
            self.path_label.textInteractionFlags() | self.path_label.TextInteractionFlag.TextSelectableByMouse
        )
        self.rows.addWidget(self.path_label)

    def choose_gif(self, emotion: str) -> None:
        source, _ = QFileDialog.getOpenFileName(
            self, "Animasyonlu GIF seç", str(Path.home()), "GIF dosyaları (*.gif)"
        )
        if not source:
            return
        source_path = Path(source)
        try:
            if source_path.suffix.casefold() != ".gif":
                raise ValueError("Yalnızca .gif dosyası seçilebilir.")
            if source_path.stat().st_size > 20 * 1024 * 1024:
                raise ValueError("GIF en fazla 20 MB olabilir.")
            target = gif_path(self.character.currentData(), emotion)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, target)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "GIF eklenemedi", str(exc))
            return
        self.refresh()

    def remove_gif(self, emotion: str) -> None:
        target = gif_path(self.character.currentData(), emotion)
        if not target.is_file():
            return
        answer = QMessageBox.question(
            self, "GIF'i kaldır", f"{target.name} dosyasını kaldırmak istiyor musun?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            target.unlink()
        except OSError as exc:
            QMessageBox.warning(self, "GIF kaldırılamadı", str(exc))
        self.refresh()
