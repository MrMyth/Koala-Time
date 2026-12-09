"""Тема оформления (QSS) и значки приложения: коала рисуется программно.

При запуске гарантируется ICO; PNG и прочие ресурсы можно пересоздать через
``tools/generate_assets.py``. Если PNG недоступен, используется нарисованная коала.
"""
import os
import struct

from PySide6.QtCore import QBuffer, QByteArray, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap

from .. import paths
from ..i18n import t

QSS = """
* { font-family: "Segoe UI", sans-serif; font-size: 13px; color: #22313a; }
QMainWindow, QDialog { background-color: #eef1f4; }
QWidget#listHost { background: transparent; }

QLabel#headerTitle { font-size: 20px; font-weight: 700; color: #14332b; }
QLabel#headerSub { color: #6d7f88; font-size: 11px; }
QLabel#nextCaption { color: #35544c; font-size: 12px; padding: 2px 2px 6px 2px; }
QLabel#noteLabel { color: #8595a0; font-size: 11px; }

QFrame#card { background-color: #ffffff; border: 1px solid #e1e7ec; border-radius: 12px; }
QFrame#cardOff { background-color: #f4f6f8; border: 1px solid #e7ebef; border-radius: 12px; }
QLabel#alarmTime { font-size: 24px; font-weight: 700; color: #1c5c50; }
QLabel#alarmTimeOff { font-size: 24px; font-weight: 700; color: #9aa7b0; }
QLabel#alarmName { font-size: 14px; font-weight: 600; }
QLabel#alarmNameOff { font-size: 14px; font-weight: 600; color: #8fa0aa; }
QLabel#metaLabel { color: #7b8b94; font-size: 11px; }
QLabel#nextLabel { color: #1d9a66; font-size: 11px; font-weight: 600; }
QLabel#dimLabel { color: #93a1aa; font-size: 11px; }
QLabel#warnLabel { color: #d2762e; font-size: 11px; font-weight: 600; }

QPushButton { background-color: #ffffff; border: 1px solid #d7dee4; border-radius: 8px; padding: 6px 12px; }
QPushButton:hover { border-color: #22a06b; color: #187a4f; }
QPushButton:disabled { color: #a9b4bb; border-color: #e4e9ed; }
QPushButton#primaryButton { background-color: #22a06b; color: #ffffff; border: none; border-radius: 10px; padding: 10px 16px; font-weight: 600; font-size: 14px; }
QPushButton#primaryButton:hover { background-color: #1e8f5f; }
QPushButton#primaryButton:pressed { background-color: #187a4f; }
QPushButton#dangerButton { color: #c0392b; }
QPushButton#dangerButton:hover { background-color: #fbe4de; border-color: #c0392b; }
QPushButton#dayChip { background-color: #edf1f4; color: #5b6b75; border: none; border-radius: 12px; padding: 5px 0; font-size: 11px; min-width: 44px; }
QPushButton#dayChip:checked { background-color: #22a06b; color: #ffffff; font-weight: 600; }

QToolButton { background-color: transparent; border: none; border-radius: 8px; padding: 4px 7px; font-size: 14px; }
QToolButton:hover { background-color: #e2e9ee; }
QToolButton:checked { background-color: #fdeccf; color: #a35b10; }
QToolButton#dangerBtn:hover { background-color: #fbe4de; color: #c0392b; }

QLineEdit, QSpinBox, QComboBox, QDateEdit, QTimeEdit {
    background-color: #ffffff; border: 1px solid #d7dee4; border-radius: 8px; padding: 6px 8px;
}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QDateEdit:focus, QTimeEdit:focus { border-color: #22a06b; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView { background: #ffffff; selection-background-color: #e6f4ee; selection-color: #187a4f; }

QTabWidget::pane { border: 1px solid #dde4e9; border-radius: 10px; background: #ffffff; top: -1px; }
QTabBar::tab { background: transparent; padding: 8px 14px; color: #62727c; border-bottom: 2px solid transparent; }
QTabBar::tab:selected { color: #187a4f; border-bottom: 2px solid #22a06b; font-weight: 600; }

QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #ccd6dd; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #b3c1ca; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }

QCheckBox { spacing: 8px; }
QMenu { background: #ffffff; border: 1px solid #dde4e9; border-radius: 10px; padding: 6px; }
QMenu::item { padding: 6px 22px 6px 12px; border-radius: 7px; }
QMenu::item:selected { background: #e6f4ee; color: #187a4f; }
QMessageBox, QInputDialog { background: #ffffff; }

QLabel#ringTitle { font-size: 26px; font-weight: 700; color: #1c5c50; }
QLabel#ringName { font-size: 18px; font-weight: 600; }
QLabel#ringWhen { font-size: 15px; color: #35544c; }
QLabel#ringBadge { background-color: #fdeccf; color: #a35b10; border-radius: 9px; padding: 2px 10px; font-size: 11px; font-weight: 600; }
"""


def apply_theme(app) -> None:
    app.setStyleSheet(QSS)


def koala_pixmap(size: int = 256) -> QPixmap:
    """Значок-коала, нарисованный кодом (никаких внешних файлов не требуется)."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = size

    def c(x: float) -> float:
        return x * s

    ear = QColor("#a8bfcf")
    ear_in = QColor("#dfe9f1")
    fur = QColor("#b9cfdd")
    dark = QColor("#26343c")

    # уши
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(ear)
    for cx, cy in ((0.24, 0.30), (0.76, 0.30)):
        p.drawEllipse(QPointF(c(cx), c(cy)), c(0.20), c(0.20))
    p.setBrush(ear_in)
    for cx, cy in ((0.24, 0.30), (0.76, 0.30)):
        p.drawEllipse(QPointF(c(cx), c(cy)), c(0.115), c(0.115))
    # голова
    p.setBrush(fur)
    p.drawEllipse(QPointF(c(0.5), c(0.56)), c(0.315), c(0.29))
    # глаза
    p.setBrush(dark)
    p.drawEllipse(QPointF(c(0.395), c(0.505)), c(0.042), c(0.05))
    p.drawEllipse(QPointF(c(0.605), c(0.505)), c(0.042), c(0.05))
    p.setBrush(Qt.GlobalColor.white)
    p.drawEllipse(QPointF(c(0.408), c(0.487)), c(0.014), c(0.014))
    p.drawEllipse(QPointF(c(0.618), c(0.487)), c(0.014), c(0.014))
    # нос
    p.setBrush(QColor("#2c3a44"))
    p.drawEllipse(QPointF(c(0.5), c(0.615)), c(0.085), c(0.062))
    # улыбка
    p.setPen(QPen(QColor("#5e7280"), max(1.0, s * 0.012)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(c(0.435), c(0.595), c(0.13), c(0.08)), 180 * 16, 180 * 16)
    p.end()
    return pm


def app_icon() -> QIcon:
    """Стандартная иконка приложения: файл из assets, иначе нарисованная коала."""
    if os.path.isfile(paths.icon_png()):
        return QIcon(paths.icon_png())
    return QIcon(koala_pixmap(64))


def pixmap_png_bytes(pm: QPixmap) -> bytes:
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QBuffer.WriteOnly)
    pm.save(buf, "PNG")
    buf.close()
    return bytes(ba)


def write_ico(png_by_size: dict, out_path: str) -> None:
    """ICO, внутри которого лежат PNG (поддерживается Windows Vista+)."""
    sizes = sorted(png_by_size)
    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = b""
    blobs = b""
    for s in sizes:
        png = png_by_size[s]
        w = s if s < 256 else 0
        entries += struct.pack("<BBBBHHII", w, w, 0, 0, 1, 32, len(png), offset)
        offset += len(png)
        blobs += png
    with open(out_path, "wb") as f:
        f.write(header + entries + blobs)


def _write_ico_from(pixmap256: QPixmap) -> None:
    sizes = (16, 32, 48, 64, 128, 256)
    png_by_size = {}
    for s in sizes:
        pm = pixmap256 if s == 256 else pixmap256.scaled(
            s, s, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        png_by_size[s] = pixmap_png_bytes(pm)
    os.makedirs(paths.assets_dir(), exist_ok=True)
    write_ico(png_by_size, paths.icon_ico())


def ensure_icon_files() -> None:
    """Гарантирует наличие assets/koala.ico: генерирует стандартную коалу при первом
    запуске (например, рядом с собранным EXE), чтобы ярлыки и уведомления были с иконкой.
    Требует созданного QApplication (использует QPixmap)."""
    if os.path.isfile(paths.icon_ico()):
        return
    try:
        os.makedirs(paths.assets_dir(), exist_ok=True)
        _write_ico_from(koala_pixmap(256))
        from ..logger import get_logger
        get_logger().info(t("log.icon_generated"), paths.icon_ico())
    except Exception as e:
        from ..logger import get_logger
        get_logger().warning(t("log.icon_generate_failed"), e)
