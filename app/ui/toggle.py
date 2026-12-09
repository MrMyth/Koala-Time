"""Переключатель в виде «таблетки» — включение/отключение будильника."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QAbstractButton

from ..i18n import t


class ToggleSwitch(QAbstractButton):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(44, 24)
        self.setToolTip(t("toggle.tooltip"))

    def hitButton(self, pos) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        on = self.isChecked()
        if on:
            bg = QColor("#22a06b") if self.isEnabled() else QColor("#9ecdb7")
        else:
            bg = QColor("#c7d2d9") if self.isEnabled() else QColor("#dde4e9")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(bg)
        p.drawRoundedRect(0, 0, 44, 24, 12, 12)
        p.setBrush(QColor("#ffffff"))
        x = 24 if on else 4
        p.drawEllipse(x, 4, 16, 16)
