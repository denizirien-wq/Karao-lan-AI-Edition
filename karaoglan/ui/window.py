from __future__ import annotations
import os, queue, threading, sys, re
from pathlib import Path
from PySide6.QtCore import QObject, Signal, Slot, QSettings, Qt
from PySide6.QtGui import QAction, QPixmap
from PySide6.QtWidgets import (QApplication, QInputDialog, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit,
                               QPushButton, QHBoxLayout, QVBoxLayout, QWidget, QSystemTrayIcon, QStyle, QLabel, QFileDialog)
from karaoglan.voice import stt, tts
from karaoglan.tools import power
from karaoglan.ui.avatar import DesktopAvatar
from karaoglan.ui.command_center import CommandCenterDialog, load_custom_commands
from karaoglan.ui import private_mode
from karaoglan.voice.gemini_live import GeminiLiveSession, GeminiLiveError
from karaoglan.config import get_secret, set_secret, load_settings
from karaoglan.translation import DeepLError, translate_text
from karaoglan import updater

class Bridge(QObject):
    """Arka plan iş parçacığı ile arayüz arasındaki köprü."""
    ask = Signal(str)
    reply = Signal(str)
    info = Signal(str)
    live_text = Signal(str)
    update_available = Signal(str, str)
    def __init__(self):
        super().__init__()
        self._answers: queue.Queue[bool] = queue.Queue()
    def confirm(self, prompt: str) -> bool:      # worker iş parçacığında çağrılır
        self.ask.emit(prompt)
        return self._answers.get()
    def answer(self, ok: bool) -> None:
        self._answers.put(ok)

class MainWindow(QMainWindow):
    def __init__(self, assistant, bridge: Bridge):
        super().__init__()
        self.assistant, self.bridge = assistant, bridge
        self._closing = False
        self.private_mode = False
        self.assistant.memory_enabled = True
        self.assistant.private_mode_enabled = False
        self.live_stop = None
        self.live_thread = None
        self.voice_stop = None
        self.voice_thread = None
        self.voice_mode = None
        self.speech_done = threading.Event()
        self.speech_done.set()
        self.setWindowTitle("Karaoğlan AI • HUNHAX"); self.resize(1440, 900); self.setMinimumSize(1120, 720)
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #09070b; color: #fff4fb; font-family: 'Segoe UI'; }
            QWidget#shell { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #09070b, stop:0.55 #17070f, stop:1 #09070b); border: 1px solid #8f123b; border-radius: 22px; }
            QLabel#brand { color: #fff4fb; font-size: 23px; font-weight: 800; padding: 7px; }
            QLabel#tagline { color: #d98da9; font-size: 10px; letter-spacing: 2px; padding-left: 10px; }
            QLabel#portrait { background: transparent; border: 0; }
            QLabel#section { color: #ff8dbb; font-size: 11px; font-weight: 800; letter-spacing: 2px; }
            QLabel#status { color: #ffb4d1; background: rgba(90,12,42,170); border: 1px solid #d62d68; border-radius: 12px; padding: 8px 12px; font-weight: 700; }
            QPlainTextEdit { background: rgba(13,8,15,235); color: #fff0f7; border: 1px solid #8f2450; border-radius: 16px; padding: 12px; font-size: 13px; }
            QLineEdit { background: rgba(19,10,19,245); color: #fff4fb; border: 1px solid #d52c72; border-radius: 19px; padding: 14px 18px; font-size: 14px; }
            QPushButton { background: rgba(31,13,25,235); color: #fff4fb; border: 1px solid #70203f; border-radius: 14px; padding: 11px 14px; font-weight: 650; }
            QPushButton:hover { background: #4a102b; border: 1px solid #ff4d9b; }
            QPushButton:checked, QPushButton#primary { background: #8f1748; border: 1px solid #ff9bc4; }
            QPushButton#nav { text-align: left; min-height: 38px; font-size: 14px; }
            QPushButton#character { text-align: left; min-height: 58px; font-size: 15px; }
            QPushButton#character:checked { background: #6d123b; border: 2px solid #ff56a1; }
            QMenuBar { background: #10090f; color: #fff4fb; padding: 5px; }
            QMenuBar::item:selected, QMenu { background: #42152c; }
        """)
        self.normal_stylesheet = self.styleSheet()
        self.log = QPlainTextEdit(readOnly=True); self.log.setMinimumHeight(115)
        self.input = QLineEdit(placeholderText="Hancock ile sohbet et...")
        self.send_btn, self.talk_btn = QPushButton("➤ Gönder"), QPushButton("🎙 Sürekli Dinle")
        self.send_btn.setObjectName("primary")
        self.talk_btn.setCheckable(True)
        self.wake_mode_btn = QPushButton("🔔 Uyandırma: Kapalı")
        self.live_btn = QPushButton("● Gemini Live Başlat")
        self.update_btn = QPushButton("↻ Güncellemeleri denetle")
        self.avatar_btn = QPushButton("Masaüstü karakteri")
        self.character_btn = QPushButton("Karakter: Hancock")
        self.sleep_btn = QPushButton("☾ Bilgisayarı uyut")
        self.wake_btn = QPushButton("☼ Uyanma bilgisi")
        self.optimize_btn = QPushButton("⚡ PC'yi optimize et")
        self.commands_btn = QPushButton("🧩 Komut Merkezi")
        self.brand = QLabel("✦ KARAOĞLAN AI  <span style='color:#ff477f'>v0.5</span>"); self.brand.setObjectName("brand")
        self.brand.setTextFormat(Qt.TextFormat.RichText)
        self.tagline = QLabel("HUNHAX • PERSONAL AI COMPANION"); self.tagline.setObjectName("tagline")
        self.main_portrait = QLabel(); self.main_portrait.setObjectName("portrait")
        self.main_portrait.setFixedSize(500, 570); self.main_portrait.setAlignment(Qt.AlignmentFlag.AlignCenter)

        shell = QWidget(); shell.setObjectName("shell")
        outer = QVBoxLayout(shell); outer.setContentsMargins(22, 16, 22, 18); outer.setSpacing(12)
        top = QHBoxLayout(); title_col = QVBoxLayout()
        title_col.addWidget(self.brand); title_col.addWidget(self.tagline); top.addLayout(title_col); top.addStretch(1)
        self.live_status = QLabel("● SİSTEM HAZIR"); self.live_status.setObjectName("status")
        top.addWidget(self.live_status); top.addWidget(self.update_btn); outer.addLayout(top)

        body = QHBoxLayout(); body.setSpacing(18)
        left = QVBoxLayout(); left.setSpacing(10)
        nav_title = QLabel("MENÜ"); nav_title.setObjectName("section"); left.addWidget(nav_title)
        for label in ("🎙  Sohbet", "▦  Araçlar", "▣  Sistem", "⚙  Ayarlar", "🔒  Gizli Mod"):
            button = QPushButton(label); button.setObjectName("nav"); left.addWidget(button)
            if "Gizli Mod" in label: button.clicked.connect(self.toggle_private_mode)
            elif "Sistem" in label: button.clicked.connect(lambda: self._ask_async("Bilgisayarımın CPU, RAM ve disk durumunu incele."))
            elif "Araçlar" in label: button.clicked.connect(self.on_translate_text)
            elif "Ayarlar" in label: button.clicked.connect(lambda: self.menuBar().actions()[0].menu().popup(self.mapToGlobal(self.rect().topLeft())))
            else: button.clicked.connect(lambda: self.input.setFocus())
        left.addSpacing(10); left.addWidget(self.wake_mode_btn); left.addWidget(self.live_btn); left.addWidget(self.avatar_btn); left.addWidget(self.commands_btn)
        left.addWidget(self.sleep_btn); left.addWidget(self.wake_btn); left.addWidget(self.optimize_btn); left.addStretch(1)
        body.addLayout(left)

        center = QVBoxLayout(); center.setSpacing(8)
        heading = QLabel("HANCOCK • YOUR AI COMPANION"); heading.setObjectName("section")
        self.character_heading = heading
        center.addWidget(heading, 0, Qt.AlignmentFlag.AlignHCenter)
        center.addWidget(self.main_portrait, 1, Qt.AlignmentFlag.AlignHCenter)
        center.addWidget(self.log)
        chat = QHBoxLayout(); chat.addWidget(self.input, 1); chat.addWidget(self.talk_btn); chat.addWidget(self.send_btn)
        center.addLayout(chat); body.addLayout(center, 1)

        right = QVBoxLayout(); right.setSpacing(12)
        characters = QLabel("KARAKTER SEÇİMİ"); characters.setObjectName("section"); right.addWidget(characters)
        self.hancock_card = QPushButton("👩  Hancock   ♥"); self.hancock_card.setObjectName("character"); self.hancock_card.setCheckable(True)
        self.benyamin_card = QPushButton("🕴  Benyamin"); self.benyamin_card.setObjectName("character"); self.benyamin_card.setCheckable(True)
        right.addWidget(self.hancock_card); right.addWidget(self.benyamin_card)
        self.gizli_status = QLabel("🔒 Gizli Mod: Kapalı"); self.gizli_status.setObjectName("status"); right.addWidget(self.gizli_status)
        right.addWidget(QLabel("✓ Yetişkin sohbet profili"))
        right.addWidget(QLabel("✓ Romantik ve samimi üslup"))
        right.addWidget(QLabel("✓ Gizli oturumda kalıcı hafıza kapalı"))
        right.addStretch(1); right.addWidget(QLabel("ANA SOHBET  •  NVIDIA NIM")); right.addWidget(QLabel("YEDEKLER  •  DEEPSEEK / OPENAI / GEMINI")); right.addWidget(QLabel("İŞLEM MOTORU  •  GROQ"))
        self.provider_health_label = QLabel("AI SUNUCULARI • Henüz istek yok")
        self.provider_health_label.setWordWrap(True)
        self.provider_health_label.setObjectName("status")
        right.addWidget(self.provider_health_label)
        body.addLayout(right); outer.addLayout(body, 1); self.setCentralWidget(shell)

        self.send_btn.clicked.connect(self.on_send); self.input.returnPressed.connect(self.on_send)
        self.talk_btn.clicked.connect(self.toggle_continuous_listening)
        self.wake_mode_btn.clicked.connect(self.toggle_wake_mode)
        self.live_btn.clicked.connect(self.toggle_live_mode)
        self.update_btn.clicked.connect(self.check_updates)
        self.sleep_btn.clicked.connect(lambda: self._ask_async("Karaoğlan uyu"))
        self.wake_btn.clicked.connect(lambda: self._ask_async("Karaoğlan uyan"))
        self.optimize_btn.clicked.connect(lambda: self._ask_async("Bilgisayarımın durumunu kontrol et ve güvenli optimizasyon öner."))
        bridge.update_available.connect(self.on_update_available)
        self.avatar = DesktopAvatar()
        self.avatar.activated.connect(self._show_main_from_avatar)
        self.avatar_btn.clicked.connect(self.toggle_avatar)
        self.commands_btn.clicked.connect(self.open_command_center)
        self.character_settings = QSettings("HUNHAX", "KaraoglanAI")
        self.state_image_paths = {}
        self._current_visual_state = "idle"
        for visual_state in ("idle", "listening", "thinking", "speaking", "happy", "sad", "angry", "surprised", "error"):
            saved_image = self.character_settings.value("state_image_" + visual_state, "")
            if saved_image and Path(saved_image).is_file():
                self.state_image_paths[visual_state] = saved_image
        self.character = self.character_settings.value("character", "hancock")
        if self.character not in ("hancock", "benyamin"):
            self.character = "hancock"
        self.assistant.active_character = self.character
        self.avatar.set_character(self.character)
        self._refresh_main_portrait()
        self.character_btn.setText("Karakter: " + ("Hancock" if self.character == "hancock" else "Benyamin"))
        self.setWindowTitle("HUNHAX KARAOĞLAN AI • " + ("Hancock" if self.character == "hancock" else "Benyamin"))
        self.character_btn.clicked.connect(self.toggle_character)
        self.hancock_card.clicked.connect(lambda: self.select_character("hancock"))
        self.benyamin_card.clicked.connect(lambda: self.select_character("benyamin"))
        self._sync_character_cards()
        for visual_state, image_path in self.state_image_paths.items():
            self.avatar.set_state_image(visual_state, image_path)
        self._refresh_main_portrait()
        bridge.ask.connect(self.on_confirm); bridge.reply.connect(self.on_reply); bridge.info.connect(self.add); bridge.live_text.connect(self.add)
        menu = self.menuBar().addMenu("Ayarlar")
        emotion_action = QAction("Karakter duygu görsellerini yönet...", self)
        emotion_action.triggered.connect(self.manage_state_images)
        menu.addAction(emotion_action)
        deepseek_action = QAction("DeepSeek API anahtarını kaydet...", self)
        deepseek_action.triggered.connect(self.on_set_deepseek_key)
        menu.addAction(deepseek_action)
        menu.addSeparator()
        act = QAction("Sesli şifre belirle...", self); act.triggered.connect(self.on_set_passphrase); menu.addAction(act)
        nvidia_key_action = QAction("NVIDIA NIM API anahtarını kaydet...", self)
        nvidia_key_action.triggered.connect(self.on_set_nvidia_key); menu.addAction(nvidia_key_action)
        openai_key_action = QAction("OpenAI API anahtarını kaydet...", self)
        openai_key_action.triggered.connect(self.on_set_openai_key); menu.addAction(openai_key_action)
        deepl_key_action = QAction("DeepL API Free anahtarını kaydet...", self)
        deepl_key_action.triggered.connect(self.on_set_deepl_key); menu.addAction(deepl_key_action)
        translate_action = QAction("Metin çevir...", self)
        translate_action.triggered.connect(self.on_translate_text); menu.addAction(translate_action)
        menu.addSeparator()
        self.private_action = QAction("🔒 Gizli Modu Aç…", self)
        self.private_action.setShortcut("Ctrl+Shift+P")
        self.private_action.triggered.connect(self.toggle_private_mode)
        menu.addAction(self.private_action)
        self.lock_action = QAction("Gizli Modu Kilitle", self)
        self.lock_action.setShortcut("Escape")
        self.lock_action.triggered.connect(self.lock_private_mode)
        self.lock_action.setEnabled(False)
        menu.addAction(self.lock_action)
        hide_action = QAction("Hızlı Gizle / Göster", self)
        hide_action.setShortcut("Ctrl+Shift+H")
        hide_action.triggered.connect(self.toggle_visibility)
        menu.addAction(hide_action)
        self.tray = QSystemTrayIcon(self.style().standardIcon(QStyle.SP_ComputerIcon), self)
        from PySide6.QtWidgets import QMenu
        self.tray_menu = QMenu()
        show_action = QAction("Sohbet penceresini aç", self)
        show_action.triggered.connect(self._show_main_from_avatar)
        quit_action = QAction("Karaoğlan'dan çık", self)
        quit_action.triggered.connect(self._quit_application)
        self.tray_menu.addAction(show_action)
        self.tray_menu.addSeparator()
        self.tray_menu.addAction(quit_action)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(lambda *_: self._show_main_from_avatar())
        self.tray.show()
        self.avatar.move(self.screen().availableGeometry().right() - self.avatar.width() - 24,
                         self.screen().availableGeometry().bottom() - self.avatar.height() - 24)
        self.avatar.show()
        self.avatar_btn.setText("Karakteri gizle")
        self.add("Karaoğlan: Merhaba. " + ("Hancock" if self.character == "hancock" else "Benyamin") + " sekreter modundayım. Size nasıl yardımcı olabilirim? 💗")


    @Slot()
    def check_updates(self) -> None:
        self.update_btn.setEnabled(False)
        self.update_btn.setText("⏳ Kontrol ediliyor...")
        root = Path(__file__).resolve().parents[2]
        def work():
            try:
                available, sha, message = updater.check_for_updates(root)
                if available:
                    self.bridge.update_available.emit(sha, message)
                else:
                    self.bridge.info.emit(message)
            except Exception as exc:
                self.bridge.info.emit(f"Güncelleme kontrolü başarısız: {exc}")
            finally:
                self.bridge.info.emit("__update_check_finished__")
        threading.Thread(target=work, daemon=True).start()

    @Slot(str, str)
    def on_update_available(self, sha: str, message: str) -> None:
        answer = QMessageBox.question(
            self, "Karaoğlan güncellemesi",
            message + "\\n\\nGüncelleme otomatik indirilecek ve kurulacak. Uygulama kapanıp yeni sürümle yeniden açılacak. Devam edilsin mi?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
        )
        if answer != QMessageBox.Yes:
            return
        root = Path(__file__).resolve().parents[2]
        try:
            updater.start_update(root, sha, os.getpid(), sys.executable)
            self.add("Güncelleme başlatıldı. Karaoğlan kapanıp yeni sürümle yeniden açılacak.")
            self.close()
        except Exception as exc:
            QMessageBox.critical(self, "Güncelleme başlatılamadı", str(exc))

    def toggle_private_mode(self) -> None:
        if self.private_mode:
            self.lock_private_mode()
            return
        if not private_mode.has_pin():
            pin, ok = QInputDialog.getText(self, "Gizli Mod PIN'i", "Yeni PIN belirle (en az 4 karakter):", QLineEdit.Password)
            if not ok:
                return
            confirm, ok2 = QInputDialog.getText(self, "PIN doğrulama", "PIN'i tekrar gir:", QLineEdit.Password)
            if not ok2 or pin != confirm:
                QMessageBox.warning(self, "PIN", "PIN'ler eşleşmedi; Gizli Mod açılmadı.")
                return
            try:
                private_mode.set_pin(pin)
            except ValueError as exc:
                QMessageBox.warning(self, "PIN", str(exc))
                return
        else:
            pin, ok = QInputDialog.getText(self, "Gizli Mod", "PIN'inizi girin:", QLineEdit.Password)
            if not ok or not private_mode.verify_pin(pin):
                if ok:
                    QMessageBox.warning(self, "Gizli Mod", "PIN yanlış.")
                return
        self.private_mode = True
        self.assistant.memory_enabled = False
        self.assistant.private_mode_enabled = True
        self.assistant.active_character = self.character
        # Özel oturum, normal sohbet geçmişinden ayrılır.
        self._normal_history = list(self.assistant.history)
        self.assistant.history.clear()
        self.setWindowTitle("HUNHAX KARAOĞLAN AI • 🔒 Gizli Mod")
        self.private_action.setText("🔒 Gizli Modu Kapat")
        self.lock_action.setEnabled(True)
        self.setStyleSheet(self.normal_stylesheet + "\nQMainWindow, QWidget { background: #100d18; } QPushButton { border-color: #b58cff; }")
        self.gizli_status.setText("🔒 Gizli Mod: Aktif")
        self.add("🔒 Gizli Mod açık. Bu modun sohbet geçmişi normal oturumdan ayrıdır; kilitleyince uygulama belleğinden temizlenir. Bulut yapay zekâ kullanılırsa mesajlar ilgili sağlayıcıya gönderilir.")

    def lock_private_mode(self) -> None:
        if not self.private_mode:
            return
        self.private_mode = False
        self.assistant.memory_enabled = True
        self.assistant.private_mode_enabled = False
        self.assistant.active_character = self.character
        self.live_stop = None
        self.live_thread = None
        self.avatar.hide()
        self.log.clear()
        self.assistant.history.clear()
        self._normal_history = []
        self.setStyleSheet(self.normal_stylesheet)
        self.gizli_status.setText("🔒 Gizli Mod: Kapalı")
        self.setWindowTitle("HUNHAX KARAOĞLAN AI • " + ("Hancock" if self.character == "hancock" else "Benyamin"))
        self.private_action.setText("🔒 Gizli Modu Aç…")
        self.lock_action.setEnabled(False)
        self.add("Gizli Mod kilitlendi. Özel oturumun ekrandaki sohbeti temizlendi.")

    def toggle_visibility(self) -> None:
        if self.isVisible():
            self.hide()
            self.avatar.hide()
        else:
            self.showNormal()
            self.raise_()
            self.activateWindow()

    def _refresh_main_portrait(self) -> None:
        custom = self.state_image_paths.get(self._current_visual_state)
        name = "boa_secretary.png" if self.character == "hancock" else "benyamin.svg"
        pixmap = QPixmap(custom) if custom and Path(custom).is_file() else QPixmap(str(Path(__file__).with_name(name)))
        self.main_portrait.setPixmap(pixmap.scaled(self.main_portrait.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def set_character_state(self, state: str) -> None:
        self._current_visual_state = state
        self.avatar.set_state(state)
        self._refresh_main_portrait()

    def manage_state_images(self) -> None:
        states = [("idle", "Bekliyor"), ("listening", "Dinliyor"), ("thinking", "Düşünüyor"),
                  ("speaking", "Konuşuyor"), ("happy", "Mutlu"), ("sad", "Üzgün"),
                  ("angry", "Kızgın"), ("surprised", "Şaşkın"), ("error", "Hata")]
        labels = [f"{label} ({key})" for key, label in states]
        selected, ok = QInputDialog.getItem(self, "Karakter duygu görselleri",
                                             "Görsel eklemek istediğin durumu seç:", labels, 0, False)
        if not ok: return
        state = states[labels.index(selected)][0]
        path, _ = QFileDialog.getOpenFileName(
            self, "Karakter görseli seç", "", "Görseller (*.png *.jpg *.jpeg *.webp)")
        if not path: return
        image = QPixmap(path)
        if image.isNull():
            QMessageBox.warning(self, "Görsel", "Seçilen görsel açılamadı.")
            return
        self.state_image_paths[state] = path
        self.character_settings.setValue("state_image_" + state, path)
        self.avatar.set_state_image(state, path)
        if self._current_visual_state == state:
            self._refresh_main_portrait()
        QMessageBox.information(self, "Karakter görselleri", f"{selected} görseli kaydedildi.")

    @Slot()
    def on_set_deepseek_key(self) -> None:
        key, ok = QInputDialog.getText(self, "DeepSeek API", "DeepSeek API anahtarını gir:",
                                       QLineEdit.Password)
        if not ok or not key.strip(): return
        try:
            set_secret("deepseek", key.strip())
            QMessageBox.information(
                self, "DeepSeek",
                "Anahtar Windows anahtar deposuna kaydedildi. DeepSeek'i etkinleştirmek için Karaoğlan'ı yeniden başlat. NVIDIA sonrasında yedek olarak kullanılacak. API kullanımı ücretlidir."
            )
        except Exception as exc:
            QMessageBox.critical(self, "DeepSeek", f"Anahtar kaydedilemedi: {exc}")

    def select_character(self, character: str) -> None:
        self.character = character if character in ("hancock", "benyamin") else "hancock"
        self.character_settings.setValue("character", self.character)
        self.assistant.active_character = self.character
        self.avatar.set_character(self.character)
        self._refresh_main_portrait()
        self.character_btn.setText("Karakter: " + ("Hancock" if self.character == "hancock" else "Benyamin"))
        self._sync_character_cards()
        self.setWindowTitle("HUNHAX KARAOĞLAN AI • " + ("Hancock" if self.character == "hancock" else "Benyamin"))
        self.input.setPlaceholderText(("Hancock" if self.character == "hancock" else "Benyamin") + " ile sohbet et...")
        self.character_heading.setText(("HANCOCK" if self.character == "hancock" else "BENYAMİN") + " • YOUR AI COMPANION")
        self.add("Karakter değiştirildi: " + ("Hancock" if self.character == "hancock" else "Benyamin"))

    def toggle_character(self) -> None:
        self.select_character("benyamin" if self.character == "hancock" else "hancock")

    def _sync_character_cards(self) -> None:
        self.hancock_card.setChecked(self.character == "hancock")
        self.benyamin_card.setChecked(self.character == "benyamin")

    def _show_main_from_avatar(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _quit_application(self) -> None:
        self._really_quit = True
        self.avatar.close()
        QApplication.quit()

    def open_command_center(self) -> None:
        dialog = CommandCenterDialog(self)
        if dialog.exec():
            self.add("Komut Merkezi güncellendi. Yeni komutlar yazılı ve sesli girişte kullanılabilir.")

    def _resolve_custom_command(self, text: str) -> str:
        normalized = " ".join(text.casefold().strip().split())
        for item in load_custom_commands():
            phrases = [p.casefold().strip() for p in item.get("phrases", []) if p.strip()]
            if normalized in phrases:
                self.bridge.info.emit(f"🧩 Özel komut: {item['name']}")
                return item["instruction"]
        return text

    def toggle_avatar(self) -> None:
        if self.avatar.isVisible():
            self.avatar.hide(); self.avatar_btn.setText("Masaüstü karakteri")
        else:
            self.avatar.move(self.screen().availableGeometry().right() - self.avatar.width() - 24,
                             self.screen().availableGeometry().bottom() - self.avatar.height() - 24)
            self.avatar.show(); self.avatar_btn.setText("Karakteri gizle")

    def add(self, text: str) -> None:
        if text == "__update_check_finished__":
            self.update_btn.setEnabled(True); self.update_btn.setText("⬆ Güncellemeleri denetle")
            return
        if text == "__speech_finished__":
            self.set_character_state("listening" if self.voice_stop is not None and not self.voice_stop.is_set() else "idle")
            self.speech_done.set()
            return
        if text == "__voice_thinking__":
            self.set_character_state("thinking"); return
        if text == "__voice_listening__":
            self.set_character_state("listening"); return
        if text == "__voice_stopped__":
            self.voice_stop = None; self.voice_thread = None; self.voice_mode = None
            self.talk_btn.setChecked(False); self.talk_btn.setText("🎙 Sürekli Dinle")
            self.wake_mode_btn.setText("🔔 Uyandırma: Kapalı")
            self.set_character_state("idle")
            self.live_status.setText("● SİSTEM HAZIR")
            return
        if text == "__live_stopped__":
            self.live_stop = None
            self.live_thread = None
            self.live_btn.setEnabled(True); self.live_btn.setText("🔴 Gemini Live Başlat")
            self.set_character_state("idle")
            return
        self.log.appendPlainText(text)

    def _ask_async(self, text: str) -> None:
        self.add(f"Sen: {text}"); self._set_busy(True); self.set_character_state("thinking")
        def work():
            try:
                answer = self.assistant.handle(text)
            except Exception as exc:
                answer = f"Karaoğlan hata verdi: {type(exc).__name__}: {exc}"
            self.bridge.reply.emit(answer)
        threading.Thread(target=work, daemon=True).start()

    @Slot()
    def on_send(self) -> None:
        text = self.input.text().strip()
        if text:
            self.input.clear(); self._ask_async(self._resolve_custom_command(text))

    def _start_voice_mode(self, mode: str) -> None:
        if self.voice_stop is not None:
            self._stop_voice_mode()
            return
        self.voice_stop = threading.Event()
        stop_event = self.voice_stop
        self.voice_mode = mode
        self.speech_done.set()
        self._set_busy(False)
        if mode == "continuous":
            self.talk_btn.setChecked(True); self.talk_btn.setText("⏹ Dinlemeyi Durdur")
            self.wake_mode_btn.setText("🔔 Uyandırma: Kapalı")
            self.add("🎙 Sürekli dinleme açık. Durdurmak için düğmeye tekrar bas.")
        else:
            self.talk_btn.setChecked(False); self.talk_btn.setText("🎙 Sürekli Dinle")
            self.wake_mode_btn.setText("🔔 Uyandırma: Açık (Karaoğlan)")
            self.add("🔔 Yerel uyandırma açık. 'Karaoğlan' de; ardından komutunu söyle. Kapatmak için düğmeye tekrar bas.")
        self.live_status.setText("● SESLİ MOD AKTİF")
        self.set_character_state("listening")

        def work():
            wake_armed = False
            while not stop_event.is_set():
                try:
                    self.bridge.info.emit("__voice_listening__")
                    audio = stt.listen_for_utterance(stop_event)
                    if stop_event.is_set():
                        break
                    if audio is None:
                        continue
                    if mode == "wake" and not wake_armed:
                        heard = stt.transcribe_local(audio).strip()
                        normalized = " ".join(re.sub(r"[^a-zçğıöşü]+", " ", heard.casefold()).split())
                        wake_words = ("karaoğlan", "karaoglan", "kara oğlan")
                        matched = next((w for w in wake_words if normalized.startswith(w)), None)
                        if not matched:
                            continue
                        remainder = normalized[len(matched):].strip()
                        self.bridge.info.emit("🔔 Uyandırma sözcüğü algılandı.")
                        if remainder:
                            text = remainder
                        else:
                            wake_armed = True
                            self.bridge.info.emit("Seni dinliyorum; komutunu söyle.")
                            continue
                    else:
                        text = stt.transcribe(audio) if mode == "continuous" else stt.transcribe_local(audio)
                    if mode == "wake" and wake_armed:
                        wake_armed = False
                    if not text.strip():
                        continue
                    self.bridge.info.emit(f"Sen (ses): {text}")
                    self.bridge.info.emit("__voice_thinking__")
                    command = self._resolve_custom_command(text)
                    try:
                        answer = self.assistant.handle(command)
                    except Exception as exc:
                        answer = f"Karaoğlan hata verdi: {type(exc).__name__}: {exc}"
                    self.speech_done.clear()
                    self.bridge.reply.emit(answer)
                    # TTS tamamlanınca on_reply bu olayı açar; sonra yeniden dinlemeye geçilir.
                    while not stop_event.is_set() and not self.speech_done.wait(0.2):
                        pass
                    if mode == "wake":
                        self.bridge.info.emit("Uyandırma bekleniyor: 'Karaoğlan'.")
                except stt.VoiceError as exc:
                    self.bridge.info.emit(str(exc))
                    if stop_event.wait(1.0):
                        break
                except Exception as exc:
                    self.bridge.info.emit(f"Ses döngüsü hatası: {type(exc).__name__}: {exc}")
                    if stop_event.wait(1.0):
                        break
            self._emit_live_signal("info", "__voice_stopped__")

        self.voice_thread = threading.Thread(target=work, name="KaraoglanVoiceLoop", daemon=True)
        self.voice_thread.start()

    def _stop_voice_mode(self) -> None:
        if self.voice_stop is not None:
            self.voice_stop.set()
            self.speech_done.set()
            self.add("Sesli dinleme kapatılıyor...")
            self.talk_btn.setEnabled(True); self.wake_mode_btn.setEnabled(True)

    @Slot()
    def toggle_continuous_listening(self) -> None:
        if self.voice_stop is not None:
            self._stop_voice_mode()
        else:
            self._start_voice_mode("continuous")

    @Slot()
    def toggle_wake_mode(self) -> None:
        if self.voice_stop is not None:
            self._stop_voice_mode()
        else:
            self._start_voice_mode("wake")

    @Slot()
    def on_talk(self) -> None:
        # Geriye dönük uyumluluk: eski çağrılar sürekli dinlemeyi başlatır/durdurur.
        self.toggle_continuous_listening()

    @Slot()
    def toggle_live_mode(self) -> None:
        if self.live_stop is not None:
            self.live_stop.set()
            self.live_btn.setEnabled(False)
            self.live_btn.setText("⏳ Kapatılıyor...")
            return
        key = get_secret("gemini")
        if not key:
            QMessageBox.warning(self, "Gemini Live", "Gemini API anahtarı kayıtlı değil. Önce Gemini anahtarını kaydedin.")
            return
        settings = load_settings()
        model = settings.models.get("gemini_live", "gemini-3.1-flash-live-preview")
        self.live_stop = threading.Event()
        stop_event = self.live_stop
        self.live_btn.setText("⏹ Gemini Live Durdur")
        self.set_character_state("listening")
        self.add(f"Gemini Live başlatılıyor ({model})...")

        def work():
            try:
                live = GeminiLiveSession(key, model)
                asyncio_run = __import__("asyncio").run
                asyncio_run(live.run(
                    stop_event,
                    lambda message: self._emit_live_signal("live_text", message),
                    lambda message: self._emit_live_signal("info", message),
                ))
                self._emit_live_signal("info", "Gemini Live oturumu kapatıldı.")
            except GeminiLiveError as exc:
                self._emit_live_signal("info", str(exc))
            except Exception as exc:
                self._emit_live_signal("info", f"Gemini Live beklenmeyen hata: {exc}")
            finally:
                self._emit_live_signal("info", "__live_stopped__")
        self.live_thread = threading.Thread(target=work, daemon=True)
        self.live_thread.start()

    def _emit_live_signal(self, signal_name: str, message: str) -> None:
        """Ignore late worker callbacks after the Qt window/bridge is closing."""
        if self._closing:
            return
        try:
            from shiboken6 import isValid
            bridge = self.bridge
            if not isValid(bridge):
                return
            getattr(bridge, signal_name).emit(message)
        except (RuntimeError, AttributeError):
            # Qt may already have destroyed the wrapped QObject during shutdown.
            return

    def _set_busy(self, busy: bool) -> None:
        # Mikrofon düğmesi dinlemeyi durdurabilmek için daima etkin kalır.
        self.input.setEnabled(not busy); self.send_btn.setEnabled(not busy)
        self.talk_btn.setEnabled(True); self.wake_mode_btn.setEnabled(True)

    def _refresh_provider_health(self) -> None:
        router = getattr(self.assistant, "router", None)
        statuses = getattr(router, "provider_status", {})
        if not statuses:
            return
        labels = {"nvidia": "NVIDIA", "deepseek": "DeepSeek", "openai": "OpenAI",
                  "gemini": "Gemini", "groq": "Groq"}
        rows = []
        for name, info in statuses.items():
            state = info.get("state", "hazır")
            latency = info.get("latency_ms")
            suffix = f" · {latency} ms" if latency is not None else ""
            rows.append(f"{labels.get(name, name)}: {state}{suffix}")
        active = getattr(router, "last_provider", None)
        active_label = labels.get(active, active) if active else "—"
        self.provider_health_label.setText("AI SUNUCULARI\nAktif: " + active_label + "\n" + " | ".join(rows))

    @Slot(str)
    def on_reply(self, answer: str) -> None:
        self._set_busy(False)
        self._refresh_provider_health()
        if answer:
            self.add(f"Karaoğlan: {answer}")
            self.set_character_state("speaking")
            character_for_reply = self.character
            def speak_and_reset():
                voice = 'tr-TR-EmelNeural' if character_for_reply == 'hancock' else 'tr-TR-AhmetNeural'
                ok = tts.speak(answer, voice=voice)
                if not ok:
                    self.bridge.info.emit("Türkçe ses üretilemedi: " + (tts.LAST_TTS_ERROR or "Türkçe ses paketi bulunamadı."))
                self.bridge.info.emit("__speech_finished__")
            threading.Thread(target=speak_and_reset, daemon=True).start()
        else:
            self.set_character_state("listening" if self.voice_stop is not None and not self.voice_stop.is_set() else "idle")
            self.speech_done.set()

    def closeEvent(self, event) -> None:
        if not getattr(self, "_really_quit", False):
            event.ignore()
            self.hide()
            self.tray.showMessage("Karaoğlan", "Masaüstü karakteri çalışmaya devam ediyor.", QSystemTrayIcon.MessageIcon.Information, 2500)
            return
        self._closing = True
        if self.live_stop is not None:
            self.live_stop.set()
        if self.voice_stop is not None:
            self.voice_stop.set(); self.speech_done.set()
        self.avatar.close()
        super().closeEvent(event)

    @Slot(str)
    def on_confirm(self, prompt: str) -> None:
        box = QMessageBox(self); box.setWindowTitle("Onay gerekiyor"); box.setText(prompt)
        ok = box.addButton("Onayla", QMessageBox.AcceptRole)
        voice = box.addButton("🎙 Şifreyle onayla", QMessageBox.ActionRole)
        box.addButton("İptal", QMessageBox.RejectRole)
        box.exec()
        clicked = box.clickedButton()
        if clicked is ok:
            self.bridge.answer(True)
        elif clicked is voice:
            self.bridge.answer(self._voice_confirm())
        else:
            self.bridge.answer(False)

    def _voice_confirm(self) -> bool:
        audio = stt.record_clip(4)
        if audio is None:
            self.add("Mikrofon yok; şifreyle onay verilemedi."); return False
        try:
            spoken = stt.transcribe_local(audio)      # şifre buluta gönderilmez
        except stt.VoiceError as e:
            self.add(str(e)); return False
        ok = power.verify_passphrase(spoken)
        self.add("Şifre doğrulandı." if ok else "Şifre yanlış veya kilitli.")
        return ok

    @Slot()
    def on_set_nvidia_key(self) -> None:
        key, ok = QInputDialog.getText(
            self, "NVIDIA NIM API", "NVIDIA API anahtarını (nvapi-...) gir:",
            QLineEdit.Password
        )
        if not ok or not key.strip():
            return
        if not key.strip().startswith("nvapi-"):
            QMessageBox.warning(self, "NVIDIA NIM", "Anahtar nvapi- ile başlamıyor. NVIDIA Build sayfasındaki API anahtarını kontrol et.")
            return
        try:
            set_secret("nvidia", key.strip())
            QMessageBox.information(
                self, "NVIDIA NIM",
                "API anahtarı Windows anahtar deposuna kaydedildi. NVIDIA NIM yeni sohbetlerde ana motor olacak."
            )
        except Exception as exc:
            QMessageBox.critical(self, "NVIDIA NIM", f"Anahtar kaydedilemedi: {exc}")

    @Slot()
    def on_set_openai_key(self) -> None:
        key, ok = QInputDialog.getText(
            self, "OpenAI API", "OpenAI API anahtarını gir:",
            QLineEdit.Password
        )
        if not ok or not key.strip():
            return
        try:
            set_secret("openai", key.strip())
            QMessageBox.information(
                self, "OpenAI",
                "API anahtarı Windows anahtar deposuna kaydedildi. Karaoğlan yeni sohbetlerde OpenAI'ı ana motor olarak kullanacak."
            )
        except Exception as exc:
            QMessageBox.critical(self, "OpenAI", f"Anahtar kaydedilemedi: {exc}")

    @Slot()
    def on_set_deepl_key(self) -> None:
        key, ok = QInputDialog.getText(self, "DeepL API Free", "DeepL API anahtarını gir:", QLineEdit.Password)
        if not ok or not key.strip():
            return
        try:
            set_secret("deepl", key.strip())
            QMessageBox.information(self, "DeepL", "DeepL API Free anahtarı Windows anahtar deposuna kaydedildi.")
        except Exception as exc:
            QMessageBox.critical(self, "DeepL", f"Anahtar kaydedilemedi: {exc}")

    @Slot()
    def on_translate_text(self) -> None:
        key = get_secret("deepl")
        if not key:
            QMessageBox.information(self, "DeepL", "Önce Ayarlar menüsünden DeepL API Free anahtarını kaydet.")
            return
        text, ok = QInputDialog.getMultiLineText(self, "DeepL çeviri", "Çevrilecek metin:")
        if not ok or not text.strip():
            return
        target, ok = QInputDialog.getText(self, "Hedef dil", "Hedef dil kodu (TR, EN, DE, RU gibi):", text="TR")
        if not ok or not target.strip():
            return
        self.add(f"DeepL çevirisi başlatıldı → {target.upper()}")
        def work():
            try:
                translated = translate_text(text, target, key)
                self.bridge.info.emit("DeepL çevirisi:\n" + translated)
            except DeepLError as exc:
                self.bridge.info.emit("DeepL: " + str(exc))
            except Exception as exc:
                self.bridge.info.emit(f"DeepL beklenmeyen hata: {type(exc).__name__}: {exc}")
        threading.Thread(target=work, daemon=True).start()

    @Slot()
    def on_set_passphrase(self) -> None:
        phrase, ok = QInputDialog.getText(self, "Sesli şifre", "Sadece kelimelerden oluşan bir şifre belirle (rakam kullanma):",
                                          QLineEdit.Password)
        if ok and phrase.strip():
            power.set_passphrase(phrase); self.add("Sesli şifre kaydedildi.")

def run(assistant, bridge: Bridge) -> int:
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    w = MainWindow(assistant, bridge); w.show()
    return app.exec()
