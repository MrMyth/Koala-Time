"""Окно срабатывания: показывается поверх остальных окон, объединяет одновременные будильники."""
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QMenu,
                               QPushButton, QToolButton, QVBoxLayout)

from ..i18n import t
from .theme import app_icon, koala_pixmap


class RingWindow(QDialog):
    closed = Signal()

    def __init__(self, entries: list, silent: bool,
                 on_snooze=None, parent=None, sound_error: bool = False):
        super().__init__(parent)
        self._entries = list(entries)
        self._on_snooze = on_snooze
        self._silent = bool(silent)
        self._sound_error = bool(sound_error)
        self._entry_widgets = []

        self.setWindowTitle(t("ring.window_title"))
        self.setWindowIcon(app_icon())
        self.setModal(False)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setWindowFlags(self.windowFlags()
                            | Qt.WindowType.WindowStaysOnTopHint)
        self.setMinimumWidth(420)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(10)
        self._root = root

        icon = QLabel()
        icon.setPixmap(koala_pixmap(72))
        icon.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        root.addWidget(icon)

        title = QLabel(t("ring.title"))
        title.setObjectName("ringTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        root.addWidget(title)

        first_when = entries[0].get("when") if entries else None
        self._when = first_when or datetime.now()
        date_label = QLabel(format_date(self._when))
        date_label.setObjectName("ringWhen")
        date_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        root.addWidget(date_label)
        self._date_label = date_label
        self._render_entries()

        self._note = QLabel()
        self._note.setObjectName("noteLabel")
        self._note.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._note.setWordWrap(True)
        root.addWidget(self._note)
        self._update_note()

        buttons = QHBoxLayout()
        snooze_btn = QToolButton()
        snooze_btn.setText(t("ring.snooze"))
        snooze_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        menu = QMenu(snooze_btn)
        for minutes in (5, 10, 15, 30):
            menu.addAction(t("ring.snooze.minutes", minutes=minutes),
                           lambda m=minutes: self._snooze(m))
        snooze_btn.setMenu(menu)
        snooze_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        buttons.addWidget(snooze_btn)
        buttons.addStretch()

        stop_btn = QPushButton(t("ring.stop"))
        stop_btn.setObjectName("primaryButton")
        stop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        stop_btn.clicked.connect(self.close)
        buttons.addWidget(stop_btn)
        root.addLayout(buttons)

        # окно должно оставаться заметным, но не перехватывать фокус вечно
        self._front_left = 4
        self._front_timer = QTimer(self)
        self._front_timer.setInterval(600)
        self._front_timer.timeout.connect(self._bring_front)
        self._front_timer.start()

    def _render_entries(self) -> None:
        for widget in self._entry_widgets:
            self._root.removeWidget(widget)
            widget.deleteLater()
        self._entry_widgets = []
        insert_at = self._root.indexOf(self._date_label)
        for e in self._entries:
            when = e.get("when") or self._when
            row = QLabel(f"{when:%H:%M}   {e.get('name') or t('ring.name_default')}")
            row.setObjectName("ringName")
            row.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            self._root.insertWidget(insert_at, row)
            self._entry_widgets.append(row)
            insert_at += 1
            badges = []
            if e.get("missed"):
                badges.append(t("ring.badge.missed"))
            if e.get("snoozed"):
                badges.append(t("ring.badge.snoozed"))
            if badges:
                badge = QLabel(t("names.separator").join(badges))
                badge.setObjectName("ringBadge")
                badge.setAlignment(Qt.AlignmentFlag.AlignHCenter)
                self._root.insertWidget(insert_at, badge)
                self._entry_widgets.append(badge)
                insert_at += 1

    def _update_note(self) -> None:
        if self._silent:
            self._note.setText(t("ring.silent_note"))
        elif self._sound_error:
            self._note.setText(t("ring.sound_error"))
        else:
            self._note.clear()
        self._note.setVisible(self._silent or self._sound_error)

    def entries(self) -> list:
        return [dict(entry) for entry in self._entries]

    def alarm_ids(self) -> set:
        return {entry.get("alarm_id") for entry in self._entries if entry.get("alarm_id")}

    def contains_alarm(self, alarm_id: str) -> bool:
        return alarm_id in self.alarm_ids()

    def remove_alarm(self, alarm_id: str) -> bool:
        original_len = len(self._entries)
        self._entries = [entry for entry in self._entries if entry.get("alarm_id") != alarm_id]
        if len(self._entries) == original_len:
            return False
        self._render_entries()
        return True

    def is_empty(self) -> bool:
        return not self._entries

    def set_silent(self, value: bool) -> None:
        self._silent = bool(value)
        self._update_note()

    def set_sound_error(self, value: bool) -> None:
        self._sound_error = bool(value)
        self._update_note()

    def _bring_front(self) -> None:
        self.raise_()
        self._front_left -= 1
        if self._front_left <= 0:
            self._front_timer.stop()

    def _snooze(self, minutes: int) -> None:
        if self._on_snooze:
            self._on_snooze(list(self._entries), minutes)
        self.close()

    def closeEvent(self, event) -> None:
        self._front_timer.stop()
        self.closed.emit()
        super().closeEvent(event)


def format_date(dt: datetime) -> str:
    return t("date.full_with_time", day=dt.day,
             month=t(f"month.{dt.month}"), year=dt.year, time=dt.strftime("%H:%M"))
