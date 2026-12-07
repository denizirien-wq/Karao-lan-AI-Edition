from __future__ import annotations
import os, queue, threading, sys
from pathlib import Path
from PySide6.QtCore import QObject, Signal, Slot, QSettings
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (QApplication, QInputDialog, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit,
                               QPushButton, QHBoxLayout, QVBoxLayout, QWidget, QSystemTrayIcon, QStyle)
from karaoglan.voice import stt, tts
from karaoglan.tools import power
from karaoglan.ui.avatar import DesktopAvatar
from karaoglan.ui import private_mode
from karaoglan.voice.gemini_live import GeminiLiveSession, GeminiLiveError
from karaoglan.config import get_secret, load_settings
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
        self.private_mode = False
        self.assistant.memory_enabled = True
        self.live_stop = None
        self.live_thread = None
        self.setWindowTitle("HUNHAX KARAOĞLAN AI • Boa Hancock Sekreter Modu"); self.resize(760, 620)
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #171020; color: #f7eafa; font-family: 'Segoe UI'; }
            QPlainTextEdit, QLineEdit { background: #24182f; color: #fff4ff; border: 1px solid #a64fc4; border-radius: 10px; padding: 9px; selection-background-color: #a64fc4; }
            QPushButton { background: #54245f; color: white; border: 1px solid #e47be8; border-radius: 9px; padding: 8px 12px; }
            QPushButton:hover { background: #773581; }
            QPushButton:disabled { color: #aa9aaf; background: #302638; }
            QMenuBar { background: #21162a; color: #f7eafa; }
            QMenuBar::item:selected, QMenu { background: #392044; }
        """)
        self.normal_stylesheet = self.styleSheet()
        self.log = QPlainTextEdit(readOnly=True)
        self.input = QLineEdit(placeholderText="Karaoğlan'a yaz veya 🎙 Konuş'a bas...")
        self.send_btn, self.talk_btn = QPushButton("Gönder"), QPushButton("🎙 Konuş (5 sn)")
        self.live_btn = QPushButton("🔴 Gemini Live Başlat")
        self.update_btn = QPushButton("⬆ Güncellemeleri denetle")
        self.avatar_btn = QPushButton("👩 Hancock")
        self.character_btn = QPushButton("Karakter: Hancock")
        row = QHBoxLayout(); row.addWidget(self.input, 1); row.addWidget(self.send_btn); row.addWidget(self.talk_btn); row.addWidget(self.live_btn); row.addWidget(self.avatar_btn); row.addWidget(self.character_btn); row.addWidget(self.update_btn)
        root = QWidget(); lay = QVBoxLayout(root); lay.addWidget(self.log, 1); lay.addLayout(row); self.setCentralWidget(root)
        self.send_btn.clicked.connect(self.on_send); self.input.returnPressed.connect(self.on_send); self.talk_btn.clicked.connect(self.on_talk)
        self.live_btn.clicked.connect(self.toggle_live_mode)
        self.update_btn.clicked.connect(self.check_updates)
        bridge.update_available.connect(self.on_update_available)
        self.avatar = DesktopAvatar()
        self.avatar_btn.clicked.connect(self.toggle_avatar)
        self.character_settings = QSettings("HUNHAX", "KaraoglanAI")
        self.character = self.character_settings.value("character", "hancock")
        if self.character not in ("hancock", "benyamin"):
            self.character = "hancock"
        self.avatar.set_character(self.character)
        self.character_btn.setText("Karakter: " + ("Hancock" if self.character == "hancock" else "Benyamin"))
        self.setWindowTitle("HUNHAX KARAOĞLAN AI • " + ("Hancock" if self.character == "hancock" else "Benyamin"))
        self.character_btn.clicked.connect(self.toggle_character)
        bridge.ask.connect(self.on_confirm); bridge.reply.connect(self.on_reply); bridge.info.connect(self.add); bridge.live_text.connect(self.add)
        menu = self.menuBar().addMenu("Ayarlar")
        act = QAction("Sesli şifre belirle...", self); act.triggered.connect(self.on_set_passphrase); menu.addAction(act)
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
        self.tray.activated.connect(lambda *_: self.show()); self.tray.show()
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
        # Özel oturum, normal sohbet geçmişinden ayrılır.
        self._normal_history = list(self.assistant.history)
        self.assistant.history.clear()
        self.setWindowTitle("HUNHAX KARAOĞLAN AI • 🔒 Gizli Mod")
        self.private_action.setText("🔒 Gizli Modu Kapat")
        self.lock_action.setEnabled(True)
        self.setStyleSheet(self.normal_stylesheet + "\nQMainWindow, QWidget { background: #100d18; } QPushButton { border-color: #b58cff; }")
        self.add("🔒 Gizli Mod açık. Bu modun sohbet geçmişi normal oturumdan ayrıdır; kilitleyince uygulama belleğinden temizlenir. Bulut yapay zekâ kullanılırsa mesajlar ilgili sağlayıcıya gönderilir.")

    def lock_private_mode(self) -> None:
        if not self.private_mode:
            return
        self.private_mode = False
        self.assistant.memory_enabled = True
        self.live_stop = None
        self.live_thread = None
        self.avatar.hide()
        self.log.clear()
        self.assistant.history.clear()
        self._normal_history = []
        self.setStyleSheet(self.normal_stylesheet)
        self.setWindowTitle("HUNHAX KARAOĞLAN AI • Boa Hancock Sekreter Modu")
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

    def toggle_character(self) -> None:
        self.character = "benyamin" if self.character == "hancock" else "hancock"
        self.character_settings.setValue("character", self.character)
        self.avatar.set_character(self.character)
        self.character_btn.setText("Karakter: " + ("Hancock" if self.character == "hancock" else "Benyamin"))
        self.setWindowTitle("HUNHAX KARAOĞLAN AI • " + ("Hancock" if self.character == "hancock" else "Benyamin"))
        self.add("Karakter değiştirildi: " + ("Hancock" if self.character == "hancock" else "Benyamin"))

    def toggle_avatar(self) -> None:
        if self.avatar.isVisible():
            self.avatar.hide(); self.avatar_btn.setText("👩 Hancock")
        else:
            self.avatar.move(self.screen().availableGeometry().right() - self.avatar.width() - 24,
                             self.screen().availableGeometry().bottom() - self.avatar.height() - 24)
            self.avatar.show(); self.avatar_btn.setText("Karakteri gizle")

    def add(self, text: str) -> None:
        if text == "__update_check_finished__":
            self.update_btn.setEnabled(True); self.update_btn.setText("⬆ Güncellemeleri denetle")
            return
        if text == "__speech_finished__":
            self.avatar.set_state("idle")
            return
        if text == "__live_stopped__":
            self.live_btn.setEnabled(True); self.live_btn.setText("🔴 Gemini Live Başlat")
            self.avatar.set_state("idle")
            return
        self.log.appendPlainText(text)

    def _ask_async(self, text: str) -> None:
        self.add(f"Sen: {text}"); self._set_busy(True); self.avatar.set_state("thinking")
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
            self.input.clear(); self._ask_async(text)

    @Slot()
    def on_talk(self) -> None:
        self._set_busy(True); self.avatar.set_state("listening"); self.add("🎙 Dinliyorum (5 sn)...")
        def work():
            audio = stt.record_clip(5)
            if audio is None:
                self.bridge.info.emit("Mikrofon bulunamadı; yazarak devam edebilirsin."); self.bridge.reply.emit(""); return
            try:
                text = stt.transcribe(audio)
            except stt.VoiceError as e:
                self.bridge.info.emit(str(e)); self.bridge.reply.emit(""); return
            if not text:
                self.bridge.reply.emit(""); return
            self.bridge.info.emit(f"Sen (ses): {text}")
            try:
                answer = self.assistant.handle(text)
            except Exception as exc:
                answer = f"Karaoğlan hata verdi: {type(exc).__name__}: {exc}"
            self.bridge.reply.emit(answer)
        threading.Thread(target=work, daemon=True).start()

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
        self.avatar.set_state("listening")
        self.add(f"Gemini Live başlatılıyor ({model})...")

        def work():
            try:
                live = GeminiLiveSession(key, model)
                asyncio_run = __import__("asyncio").run
                asyncio_run(live.run(stop_event, self.bridge.live_text.emit, self.bridge.info.emit))
                self.bridge.info.emit("Gemini Live oturumu kapatıldı.")
            except GeminiLiveError as exc:
                self.bridge.info.emit(str(exc))
            except Exception as exc:
                self.bridge.info.emit(f"Gemini Live beklenmeyen hata: {exc}")
            finally:
                self.live_stop = None
                self.bridge.info.emit("__live_stopped__")
        self.live_thread = threading.Thread(target=work, daemon=True)
        self.live_thread.start()

    def _set_busy(self, busy: bool) -> None:
        # yalnızca ana iş parçacığından çağrılır; iki konuşma aynı anda asistana girmesin
        self.input.setEnabled(not busy); self.send_btn.setEnabled(not busy); self.talk_btn.setEnabled(not busy)

    @Slot(str)
    def on_reply(self, answer: str) -> None:
        self._set_busy(False)
        if answer:
            self.add(f"Karaoğlan: {answer}")
            self.avatar.set_state("speaking")
            def speak_and_reset():
                voice = 'tr-TR-EmelNeural' if self.character == 'hancock' else 'tr-TR-AhmetNeural'
                ok = tts.speak(answer, voice=voice)
                if not ok:
                    self.bridge.info.emit("Türkçe ses üretilemedi: " + (tts.LAST_TTS_ERROR or "Türkçe ses paketi bulunamadı."))
                self.bridge.info.emit("__speech_finished__")
            threading.Thread(target=speak_and_reset, daemon=True).start()
        else:
            self.avatar.set_state("idle")

    def closeEvent(self, event) -> None:
        if self.live_stop is not None:
            self.live_stop.set()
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
    def on_set_passphrase(self) -> None:
        phrase, ok = QInputDialog.getText(self, "Sesli şifre", "Sadece kelimelerden oluşan bir şifre belirle (rakam kullanma):",
                                          QLineEdit.Password)
        if ok and phrase.strip():
            power.set_passphrase(phrase); self.add("Sesli şifre kaydedildi.")

def run(assistant, bridge: Bridge) -> int:
    app = QApplication.instance() or QApplication([])
    w = MainWindow(assistant, bridge); w.show()
    return app.exec()
