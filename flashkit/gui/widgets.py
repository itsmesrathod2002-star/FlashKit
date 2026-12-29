"""Custom painted widgets of the main window."""
import ctypes
import math
import sys

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget

from flashkit.gui.themes import palette
from flashkit.gui.toolkit import convert_size


def animations_enabled() -> bool:
    """Follow the "Animation effects" accessibility setting of Windows."""
    if sys.platform == "win32":
        try:
            value = ctypes.c_int(1)
            if ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(value), 0):
                return bool(value.value)
        except Exception:
            pass
    return True


class ConnectionScene(QWidget):
    """
    A phone and its USB cable. Shows what to do (hold the volume keys, plug in)
    and what is going on (data running through the cable, connected, failed).
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(170, 216)
        self.state = "waiting"
        self._colors = palette(True)
        self._time = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        self._animated = animations_enabled()

    def set_dark(self, is_dark: bool):
        self._colors = palette(is_dark)
        self.update()

    def set_state(self, state: str):
        if state != self.state:
            self.state = state
            self._time = 0.0
        self._update_timer()
        self.update()

    def _update_timer(self):
        # Only the states in which something is happening are animated
        if self._animated and self.isVisible() and self.state in ("waiting", "connecting"):
            self._timer.start()
        else:
            self._timer.stop()

    def showEvent(self, event):
        super().showEvent(event)
        self._update_timer()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._timer.stop()

    def _tick(self):
        self._time += 0.033
        self.update()

    def paintEvent(self, _event):
        c = self._colors
        color = QColor({"connected": c["accent"], "connecting": c["write"], "error": c["erase"]}
                       .get(self.state, c["accent"]))
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx = self.width() / 2
        body = QRectF(cx - 39, 10, 78, 140)

        # Volume keys, highlighted while the user has to hold them
        pulse = 0.5 + 0.5 * math.sin(self._time * 3)
        for top in (40, 60):
            key = QRectF(body.left() - 5, top, 5, 16)
            if self.state == "waiting":
                glow = QColor(color)
                glow.setAlphaF(0.12 + 0.22 * pulse)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(glow)
                p.drawRoundedRect(key.adjusted(-6, -3, 1, 3), 5, 5)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color if self.state == "waiting" else QColor(c["strong"]))
            p.drawRoundedRect(key, 2, 2)

        # Phone
        p.setPen(QPen(QColor(c["strong"]), 2))
        p.setBrush(QColor(c["raised"]))
        p.drawRoundedRect(body, 13, 13)
        screen = body.adjusted(6, 6, -6, -6)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(c["bg"]))
        p.drawRoundedRect(screen, 8, 8)
        p.setBrush(QColor(c["strong"]))
        p.drawEllipse(QPointF(cx, 23), 2.2, 2.2)
        self._paint_screen(p, screen, color)

        # Cable: slides towards the port while waiting
        gap = 0.0
        if self.state == "waiting":
            gap = 12 + 7 * math.cos(self._time * 1.6)
        elif self.state == "error":
            gap = 12
        plug_top = body.bottom() + 1 + gap
        cable_color = QColor(c["strong"]) if self.state in ("waiting", "error") else color
        path = QPainterPath(QPointF(cx, plug_top + 22))
        path.cubicTo(QPointF(cx, 212), QPointF(cx + 14, 205), QPointF(self.width() + 4, 206))
        p.setBrush(Qt.BrushStyle.NoBrush)
        faded = QColor(cable_color)
        if self.state == "connecting":
            faded.setAlphaF(0.35)
        p.setPen(QPen(faded, 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawPath(path)
        if self.state == "connecting":
            flow = QPen(color, 5, Qt.PenStyle.CustomDashLine, Qt.PenCapStyle.RoundCap)
            flow.setDashPattern([0.1, 3])
            flow.setDashOffset(self._time * 7)
            p.setPen(flow)
            p.drawPath(path)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(c["muted"]))
        p.drawRoundedRect(QRectF(cx - 6, plug_top, 12, 8), 2, 2)
        p.setBrush(cable_color)
        p.drawRoundedRect(QRectF(cx - 9, plug_top + 7, 18, 16), 4, 4)
        p.end()

    def _paint_screen(self, p, screen, color):
        center = screen.center()
        if self.state == "connecting":
            y = screen.top() + 14 + (screen.height() - 28) * (0.5 + 0.5 * math.sin(self._time * 2.4))
            glow = QColor(color)
            glow.setAlphaF(0.18)
            p.setBrush(glow)
            p.drawRoundedRect(QRectF(screen.left() + 6, y - 7, screen.width() - 12, 14), 4, 4)
            p.setBrush(color)
            p.drawRoundedRect(QRectF(screen.left() + 6, y - 1, screen.width() - 12, 2), 1, 1)
            return
        if self.state == "waiting":
            return  # the phone has to be off
        soft = QColor(color)
        soft.setAlphaF(0.18)
        p.setBrush(soft)
        p.drawEllipse(center, 21, 21)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(color, 3.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        if self.state == "connected":
            p.drawPolyline([center + QPointF(-8, 0), center + QPointF(-2, 6), center + QPointF(9, -6)])
        else:
            p.drawLine(center + QPointF(0, -9), center + QPointF(0, 2))
            p.drawPoint(center + QPointF(0, 9))


class ConnectionSteps(QWidget):
    """The stages of a connection. Shows how far it got, also after a failure."""
    STEPS = ("Find phone", "Handshake", "Start agent", "Ready")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(340, 46)
        self.setMaximumWidth(520)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.current = 0
        self.failed = False
        self._colors = palette(True)

    def set_dark(self, is_dark: bool):
        self._colors = palette(is_dark)
        self.update()

    def set_step(self, current: int, failed: bool = False):
        """Steps before current are done, len(STEPS) = everything done."""
        self.current, self.failed = current, failed
        name = self.STEPS[min(current, len(self.STEPS) - 1)]
        self.setAccessibleName(f"Connection step: {name}{' failed' if failed else ''}")
        self.update()

    def paintEvent(self, _event):
        c = self._colors
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        width = self.width() / len(self.STEPS)
        font = QFont(self.font())
        font.setPointSizeF(9)
        p.setFont(font)
        for i, label in enumerate(self.STEPS):
            x = i * width
            done, active = i < self.current, i == self.current
            color = QColor(c["line"])
            if done:
                color = QColor(c["accent"])
            elif active:
                color = QColor(c["erase"] if self.failed else c["write"] if i else c["accent"])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color)
            p.drawRoundedRect(QRectF(x, 8, width - 8, 5), 2.5, 2.5)
            p.setPen(QColor(c["text"] if active else c["muted"] if done else c["faint"]))
            p.drawText(QRectF(x, 18, width - 8, 24), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)
        p.end()


class FlashMap(QWidget):
    """
    Partitions in the order they have on the flash. Widths grow with the size,
    but compressed, as "misc" would be invisible next to "userdata" otherwise.
    """
    clicked = Signal(str)

    def __init__(self, parent=None, color: str = "accent"):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumHeight(46)
        self.setMaximumHeight(46)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAccessibleName("Partition map")
        self._color = color
        self._colors = palette(True)
        self._partitions = []
        self._selected = set()
        self._hover = None
        self._matching = None

    def set_dark(self, is_dark: bool):
        self._colors = palette(is_dark)
        self.update()

    def set_partitions(self, partitions):
        self._partitions = list(partitions)
        self._selected = set()
        self._matching = None
        self.setVisible(bool(self._partitions))
        self.update()

    def set_selected(self, names):
        self._selected = set(names)
        self.update()

    def set_matching(self, names):
        """Dim everything else while searching, None = no search."""
        self._matching = names
        self.update()

    def _segments(self):
        if not self._partitions:
            return
        weights = [max(size, 1) ** 0.3 for _, size in self._partitions]
        count = len(weights)
        minimum = min(5.0, self.width() / count)
        scale = max(self.width() - minimum * count, 0) / sum(weights)
        x = 0.0
        for (name, size), weight in zip(self._partitions, weights):
            width = minimum + weight * scale
            yield name, size, QRectF(x, 0, max(width - 2, 1), self.height())
            x += width

    def _at(self, x):
        for name, size, rect in self._segments():
            if rect.left() <= x < rect.right() + 2:
                return name, size
        return None

    def mouseMoveEvent(self, event):
        hit = self._at(event.position().x())
        name = hit[0] if hit else None
        if name != self._hover:
            self._hover = name
            self.setCursor(Qt.CursorShape.PointingHandCursor if name else Qt.CursorShape.ArrowCursor)
            self.update()

    def leaveEvent(self, event):
        self._hover = None
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        hit = self._at(event.position().x())
        if hit and event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(hit[0])

    def event(self, event):
        if event.type() == QEvent.Type.ToolTip:
            hit = self._at(event.pos().x())
            if hit:
                QToolTip.showText(event.globalPos(), f"{hit[0]}  ·  {convert_size(hit[1])}", self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)

    def paintEvent(self, _event):
        c = self._colors
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = QFont(self.font())
        font.setPointSizeF(8.5)
        p.setFont(font)
        metrics = QFontMetrics(font)
        for name, _size, rect in self._segments():
            selected = name in self._selected
            fill = QColor(c[self._color] if selected else c["hover"] if name == self._hover else c["raised"])
            p.setOpacity(0.3 if self._matching is not None and name not in self._matching else 1.0)
            p.setBrush(fill)
            p.setPen(QPen(QColor(c[self._color] if selected or name == self._hover else c["line"]), 1))
            radius = min(4.0, rect.width() / 2)
            p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
            if metrics.horizontalAdvance(name) + 10 <= rect.width():
                p.setPen(QColor(c["on_" + self._color] if selected else c["muted"]))
                p.drawText(rect, Qt.AlignmentFlag.AlignCenter, name)
        p.end()
