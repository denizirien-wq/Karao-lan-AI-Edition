from __future__ import annotations

import math
from PySide6.QtCore import Qt, QTimer, QPoint, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont, QPixmap
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel


class DesktopAvatar(QWidget):
    """Hafif, şeffaf masaüstü karakteri. Gerçek video wallpaper değil; etkileşimli HUD katmanı."""
    activated = Signal()

    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(270, 440)
        self.character = "hancock"
        self.state = "idle"
        self.cpu = 0
        self.ram = 0
        self._tick = 0
        self._drag_pos: QPoint | None = None
        self.portrait = QPixmap(str(__import__('pathlib').Path(__file__).with_name('boa_secretary.png')))
        self.status = QLabel("HAZIR • SİZİ DİNLİYORUM", self)
        self.status.setGeometry(12, 374, 246, 27)
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setStyleSheet("color:#ffe4fa;background:rgba(30,12,40,220);border:1px solid #f06bdf;border-radius:9px;font: bold 10px 'Segoe UI';")
        self.metrics = QLabel("CPU --%   RAM --%", self)
        self.metrics.setGeometry(12, 404, 246, 22)
        self.metrics.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.metrics.setStyleSheet("color:#e8d7f5;background:rgba(30,12,40,210);border:1px solid rgba(205,120,230,130);border-radius:7px;font: 9px 'Segoe UI';")
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._animate)
        self.timer.start(80)
        self.stats_timer = QTimer(self)
        self.stats_timer.timeout.connect(self._refresh_stats)
        self.stats_timer.start(2000)
        self._refresh_stats()

    def set_character(self, character: str):
        self.character = character if character in {"hancock", "benyamin"} else "hancock"
        self.update()

    def set_state(self, state: str):
        self.state = state if state in {"idle", "listening", "thinking", "speaking"} else "idle"
        labels = {"idle": "HAZIR • SİZİ DİNLİYORUM", "listening": "🎙 DİNLİYORUM...", "thinking": "✦ DÜŞÜNÜYORUM...", "speaking": "♥ KONUŞUYORUM..."}
        self.status.setText(labels[self.state])
        self.update()

    def _refresh_stats(self):
        try:
            import psutil
            self.cpu = psutil.cpu_percent(interval=None)
            self.ram = psutil.virtual_memory().percent
            self.metrics.setText(f"CPU {self.cpu:.0f}%   RAM {self.ram:.0f}%")
        except Exception:
            self.metrics.setText("SİSTEM VERİSİ YOK")

    def _animate(self):
        self._tick += 1
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        pulse = 0.5 + 0.5 * math.sin(self._tick / 7)
        # Yumuşak pembe-mor halo
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(220, 80, 230, int(18 + 22 * pulse)))
        p.drawEllipse(8, 5, 254, 365)
        if self.character == "hancock" and not self.portrait.isNull():
            target = self.portrait.scaled(260, 368, Qt.AspectRatioMode.KeepAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation)
            x = (self.width() - target.width()) // 2
            p.drawPixmap(x, 0, target)
        elif self.character == "benyamin":
            # Benyamin: çizilmiş, dosya gerektirmeyen anime tarzı erkek avatar.
            p.setPen(QPen(QColor(245, 190, 255, 230), 2))
            p.setBrush(QColor(28, 20, 43, 235)); p.drawRoundedRect(43, 24, 184, 330, 65, 65)
            p.setBrush(QColor(35, 25, 34)); p.drawEllipse(62, 42, 146, 150)
            p.setBrush(QColor(238, 190, 157)); p.drawEllipse(82, 65, 106, 125)
            p.setBrush(QColor(35, 25, 34)); p.drawPolygon([QPoint(80,105), QPoint(75,65), QPoint(111,36), QPoint(178,49), QPoint(199,96), QPoint(174,82), QPoint(151,94), QPoint(130,72), QPoint(105,103)])
            p.setPen(QPen(QColor(55, 35, 45), 3)); p.drawLine(105, 120, 121, 120); p.drawLine(151, 120, 167, 120)
            p.setPen(QPen(QColor(160, 70, 110), 2)); p.drawArc(124, 145, 25, 12, 200*16, 140*16)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(34, 31, 49)); p.drawRoundedRect(74, 190, 122, 153, 32, 32)
            p.setBrush(QColor(210, 90, 210, 210)); p.drawPolygon([QPoint(133, 194), QPoint(116, 227), QPoint(133, 250), QPoint(151, 227)])
        # Konuşma sırasında karakterin yanında küçük ses ışığı
        if self.state == "speaking":
            p.setPen(QPen(QColor(255, 125, 230, int(100 + 120 * pulse)), 3))
            p.drawArc(8, 80, 30, 90, 70 * 16, 220 * 16)
            p.drawArc(232, 80, 30, 90, 70 * 16, 220 * 16)
        p.setPen(QPen(QColor(255, 160, 235, 210), 1))
        p.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        p.drawText(0, 370, 270, 18, Qt.AlignmentFlag.AlignCenter, ("HUNHAX • HANCOCK" if self.character == "hancock" else "HUNHAX • BENYAMİN"))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.activated.emit()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
