from __future__ import annotations
import math
from PySide6.QtCore import Qt, QTimer, QPoint, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QFont, QPixmap, QBrush, QMovie
from PySide6.QtWidgets import QWidget, QLabel
from pathlib import Path
from .gif_manager import gif_path

class DesktopAvatar(QWidget):
    """Hafif masaüstü karakteri; durum, ağız ve mimik animasyonları içerir."""
    activated = Signal()
    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(168, 292)
        self.character = "hancock"
        self.state = "idle"
        self.cpu = self.ram = 0
        self._tick = 0
        self._drag_pos: QPoint | None = None
        self._movies: dict[tuple[str, str], QMovie] = {}
        self._active_movie: QMovie | None = None
        base = Path(__file__).parent
        self.portraits = {"hancock": QPixmap(str(base / "boa_secretary.png")), "benyamin": QPixmap(str(base / "benyamin.svg"))}
        self.portrait = self.portraits["hancock"]
        self.status = QLabel("HAZIR • SİZİ DİNLİYORUM", self)
        self.status.setGeometry(7, 240, 154, 22); self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setStyleSheet("color:#ffe4fa;background:rgba(30,12,40,220);border:1px solid #f06bdf;border-radius:9px;font:bold 8px 'Segoe UI';")
        self.metrics = QLabel("CPU --%   RAM --%", self)
        self.metrics.setGeometry(7, 265, 154, 19); self.metrics.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.metrics.setStyleSheet("color:#e8d7f5;background:rgba(30,12,40,210);border:1px solid rgba(205,120,230,130);border-radius:7px;font:8px 'Segoe UI';")
        self.timer = QTimer(self); self.timer.timeout.connect(self._animate); self.timer.start(70)
        self.stats_timer = QTimer(self); self.stats_timer.timeout.connect(self._refresh_stats); self.stats_timer.start(2000)
        self._refresh_stats()

    def set_character(self, character: str):
        self.character = character if character in {"hancock", "benyamin"} else "hancock"
        self.portrait = self.portraits[self.character]
        self._set_active_movie()
        self.update()

    def _movie_for(self, emotion: str) -> QMovie | None:
        key = (self.character, emotion)
        if key in self._movies:
            return self._movies[key]
        try:
            path = gif_path(self.character, emotion)
        except ValueError:
            return None
        if not path.is_file():
            return None
        movie = QMovie(str(path))
        movie.setCacheMode(QMovie.CacheMode.CacheNone)
        if not movie.isValid():
            return None
        movie.frameChanged.connect(lambda _frame: self.update())
        movie.finished.connect(lambda current=movie: current.start())
        self._movies[key] = movie
        return movie

    def _set_active_movie(self):
        movie = self._movie_for(self.state)
        if movie is None and self.state in {
            "happy", "laughing", "sad", "crying", "embarrassed", "surprised"
        }:
            movie = self._movie_for("speaking")
        if movie is self._active_movie:
            return
        if self._active_movie is not None:
            self._active_movie.stop()
        self._active_movie = movie
        if movie is not None:
            movie.start()

    def reload_gifs(self):
        if self._active_movie is not None:
            self._active_movie.stop()
        for movie in self._movies.values():
            movie.stop()
        self._movies.clear()
        self._active_movie = None
        self._set_active_movie()
        self.update()

    def set_state(self, state: str):
        allowed = {
            "idle", "listening", "thinking", "speaking",
            "happy", "laughing", "sad", "crying", "embarrassed", "surprised",
        }
        self.state = state if state in allowed else "idle"
        labels = {
            "idle": "HAZIR • SİZİ DİNLİYORUM",
            "listening": "🎙 DİNLİYORUM...",
            "thinking": "✦ DÜŞÜNÜYORUM...",
            "speaking": "♥ KONUŞUYORUM...",
            "happy": "☺ MUTLU",
            "laughing": "☺ GÜLÜYOR",
            "sad": "☹ ÜZGÜN",
            "crying": "☹ AĞLIYOR",
            "embarrassed": "☺ UTANIYOR",
            "surprised": "✦ ŞAŞIRDI",
        }
        self.status.setText(labels[self.state])
        self._set_active_movie()
        self.update()

    def _refresh_stats(self):
        try:
            import psutil
            self.cpu = psutil.cpu_percent(interval=None); self.ram = psutil.virtual_memory().percent
            self.metrics.setText(f"CPU {self.cpu:.0f}%   RAM {self.ram:.0f}%")
        except Exception: self.metrics.setText("SİSTEM VERİSİ YOK")

    def _animate(self):
        self._tick += 1
        self.update()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        pulse = .5 + .5 * math.sin(self._tick / 7)
        bob = math.sin(self._tick / 9) * (1.5 if self.state == "idle" else 0.7)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(220,80,230,int(18+22*pulse))); p.drawEllipse(5,3,158,232)
        frame = self._active_movie.currentPixmap() if self._active_movie else QPixmap()
        source = frame if not frame.isNull() else self.portrait
        if not source.isNull():
            target = source.scaled(158, 232, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            x = (self.width() - target.width()) // 2
            p.save(); p.translate(0, bob); p.drawPixmap(x, 0, target); p.restore()
        # GIF kullanıldığında üzerine çizilen yapay mimikler kapatılır.
        if frame.isNull():
            face_x, face_y = 84, 105
            blink = (self._tick % 83) in (0, 1, 2)
            p.setPen(QPen(QColor(70, 35, 55, 210), 1.2))
            p.setBrush(QColor(255, 220, 230, 210) if self.state == "speaking" else QColor(255, 220, 230, 0))
            if blink:
                p.drawLine(face_x - 13, face_y - 12, face_x - 5, face_y - 12)
                p.drawLine(face_x + 5, face_y - 12, face_x + 13, face_y - 12)
            if self.state == "speaking":
                mouth_h = 2 + int(7 * (0.5 + 0.5 * math.sin(self._tick * 1.7)))
                p.setBrush(QColor(95, 22, 48, 225))
                p.setPen(QPen(QColor(255, 170, 205, 230), 1))
                p.drawEllipse(face_x - 5, face_y + 5, 10, mouth_h)
            elif self.state == "listening":
                p.setBrush(QColor(255, 170, 205, 210))
                p.drawEllipse(face_x - 3, face_y + 7, 6, 3)
            elif self.state == "thinking":
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawArc(face_x - 5, face_y + 4, 11, 7, 15 * 16, 150 * 16)
            if self.state == "speaking":
                p.setPen(QPen(QColor(255, 125, 230, int(100 + 120 * pulse)), 3))
                p.drawArc(3, 65, 20, 65, 70 * 16, 220 * 16)
                p.drawArc(145, 65, 20, 65, 70 * 16, 220 * 16)
        p.setPen(QPen(QColor(255,160,235,210),1)); p.setFont(QFont("Segoe UI",9,QFont.Weight.Bold))
        p.drawText(0,234,168,16,Qt.AlignmentFlag.AlignCenter,"HUNHAX • "+("HANCOCK" if self.character=="hancock" else "BENYAMİN"))

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self._drag_pos=event.globalPosition().toPoint()-self.frameGeometry().topLeft(); self.activated.emit()
    def mouseMoveEvent(self,event):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint()-self._drag_pos)
    def mouseReleaseEvent(self,event): self._drag_pos=None
