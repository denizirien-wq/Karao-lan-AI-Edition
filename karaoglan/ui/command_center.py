from __future__ import annotations
import json
from pathlib import Path
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QListWidget, QMessageBox
from karaoglan.config import default_dir

def _path() -> Path:
    return default_dir() / "custom_commands.json"

def load_custom_commands() -> list[dict]:
    path = _path()
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []

def save_custom_commands(items: list[dict]) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

class CommandCenterDialog(QDialog):
    """Kullanıcının doğal dilde tetiklenen komut eşlemelerini yönettiği ekran."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Karaoğlan • Komut Merkezi")
        self.resize(650, 520)
        self.items = load_custom_commands()
        root = QVBoxLayout(self)
        root.addWidget(QLabel("Kendi komutlarını oluştur. Yazdığın veya söylediğin ifade, tanımladığın talimata dönüştürülür."))
        self.list = QListWidget()
        root.addWidget(self.list, 1)
        self.name = QLineEdit(placeholderText="Komut adı (ör. PC kontrol)")
        self.phrases = QLineEdit(placeholderText="Tetikleyici ifadeler (virgülle ayır)")
        self.instruction = QPlainTextEdit()
        self.instruction.setPlaceholderText("Karaoğlan'a gönderilecek talimat. Örnek: CPU, RAM ve disk kullanımını salt okunur incele.")
        root.addWidget(self.name)
        root.addWidget(self.phrases)
        root.addWidget(self.instruction)
        row = QHBoxLayout()
        add = QPushButton("＋ Komut ekle / güncelle")
        delete = QPushButton("− Seçileni sil")
        close = QPushButton("Kaydet ve kapat")
        row.addWidget(add)
        row.addWidget(delete)
        row.addWidget(close)
        root.addLayout(row)
        add.clicked.connect(self.add_item)
        delete.clicked.connect(self.delete_item)
        close.clicked.connect(self.accept)
        self.list.currentRowChanged.connect(self.load_selected)
        self.refresh()

    def refresh(self):
        self.list.clear()
        for item in self.items:
            self.list.addItem(f"{item.get('name','Komut')} — {', '.join(item.get('phrases', []))}")

    def add_item(self):
        name = self.name.text().strip()
        phrases = [p.strip() for p in self.phrases.text().split(",") if p.strip()]
        instruction = self.instruction.toPlainText().strip()
        if not name or not phrases or not instruction:
            QMessageBox.warning(self, "Eksik bilgi", "Komut adı, en az bir tetikleyici ve talimat gerekli.")
            return
        normalized = {p.casefold() for p in phrases}
        self.items = [x for x in self.items if not normalized.intersection({p.casefold() for p in x.get("phrases", [])})]
        self.items.append({"name": name, "phrases": phrases, "instruction": instruction})
        save_custom_commands(self.items)
        self.refresh()
        self.name.clear()
        self.phrases.clear()
        self.instruction.clear()

    def delete_item(self):
        row = self.list.currentRow()
        if row < 0:
            return
        self.items.pop(row)
        save_custom_commands(self.items)
        self.refresh()

    def load_selected(self, row):
        if row < 0 or row >= len(self.items):
            return
        item = self.items[row]
        self.name.setText(item.get("name", ""))
        self.phrases.setText(", ".join(item.get("phrases", [])))
        self.instruction.setPlainText(item.get("instruction", ""))
