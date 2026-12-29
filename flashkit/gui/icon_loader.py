# Fresh vector SVG icon & pixmap loader for MTKClient QC UI
import os
from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

ICONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")


def icon_path(name: str) -> str:
    if not name.endswith(".svg"):
        name = f"{name}.svg"
    return os.path.join(ICONS_DIR, name)


def _load_svg_bytes(name: str, color: str = None) -> QByteArray:
    path = icon_path(name)
    with open(path, "r", encoding="utf-8") as f:
        data = f.read()
    if color:
        data = data.replace("currentColor", color)
    return QByteArray(data.encode("utf-8"))


def svg_pixmap(name: str, size: int = 24, color: str = None, dpr: float = 2.0, height: int = None) -> QPixmap:
    w = size
    h = height if height is not None else size
    pw = int(round(w * dpr))
    ph = int(round(h * dpr))
    raw = _load_svg_bytes(name, color=color)
    renderer = QSvgRenderer(raw)
    pm = QPixmap(pw, ph)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    renderer.render(painter, QRectF(0, 0, pw, ph))
    painter.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def svg_icon(name: str, size: int = 18, color: str = None, disabled_color: str = None, gap: int = 0) -> QIcon:
    """gap: transparent space at the right, to keep a distance to the label."""
    def render(icon_color):
        pixmap = svg_pixmap(name, size=size, color=icon_color, dpr=2.0)
        if not gap:
            return pixmap
        wide = QPixmap(int((size + gap) * 2), int(size * 2))
        wide.setDevicePixelRatio(2.0)
        wide.fill(Qt.GlobalColor.transparent)
        painter = QPainter(wide)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()
        return wide

    icon = QIcon(render(color))
    if disabled_color:
        icon.addPixmap(render(disabled_color), QIcon.Mode.Disabled)
    return icon


def app_logo_icon() -> QIcon:
    icon = QIcon()
    for px in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(svg_pixmap("app_logo", size=px, dpr=1.0))
    return icon
