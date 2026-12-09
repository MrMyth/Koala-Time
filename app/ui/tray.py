"""Значок в системном трее и его меню."""
from datetime import datetime

from PySide6.QtCore import QObject
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from .. import scheduler
from ..i18n import t
from ..logger import get_logger
from .theme import app_icon

log = get_logger()


class TrayController(QObject):
    def __init__(self, mainwin, config, alarms, parent=None):
        super().__init__(parent)
        if not QSystemTrayIcon.isSystemTrayAvailable():
            raise RuntimeError(t("tray.unavailable"))

        self._win = mainwin
        self._config = config
        self._alarms = alarms

        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.setToolTip(t("tray.tooltip"))

        menu = QMenu()

        self.open_action = QAction(t("tray.open"), menu)
        self.open_action.triggered.connect(mainwin.show_from_tray)
        menu.addAction(self.open_action)

        self.silent_action = QAction(t("tray.silent"), menu)
        self.silent_action.setCheckable(True)
        self.silent_action.toggled.connect(self._on_silent_toggle)
        menu.addAction(self.silent_action)

        self.next_action = QAction(t("tray.next"), menu)
        self.next_action.triggered.connect(self._show_next)
        menu.addAction(self.next_action)

        menu.addSeparator()

        quit_action = QAction(t("tray.quit"), menu)
        quit_action.triggered.connect(QApplication.quit)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_activated)
        self.sync_silent(bool(config.get("silent_mode")))
        self.tray.show()

    @property
    def available(self) -> bool:
        return QSystemTrayIcon.isSystemTrayAvailable()

    @property
    def can_notify(self) -> bool:
        return self.available and self.tray.supportsMessages()

    def _on_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._win.show_from_tray()

    def _on_silent_toggle(self, checked: bool) -> None:
        self._win.set_silent(checked)

    def sync_silent(self, value: bool) -> None:
        self.silent_action.blockSignals(True)
        self.silent_action.setChecked(value)
        self.silent_action.blockSignals(False)
        self.tray.setToolTip(t("tray.tooltip.silent") if value else t("tray.tooltip"))

    def _show_next(self) -> None:
        now = datetime.now()
        best, best_alarm = None, None
        for a in self._alarms.alarms:
            nt = scheduler.next_trigger(a, now)
            if nt and (best is None or nt < best):
                best, best_alarm = nt, a
        if best is None:
            self.notify(t("tray.next.title"), t("caption.no_active"))
        else:
            self.notify(t("tray.next.title"),
                        t("name.value", name=best_alarm.name,
                          value=scheduler.humanize_next(best, now)))

    def notify(self, title: str, text: str) -> bool:
        if not self.can_notify:
            return False
        try:
            self.tray.showMessage(title, text, self.tray.icon(), 4000)
            return self.can_notify
        except Exception as e:
            log.warning(t("log.tray_notify_failed"), e)
            return False
