"""Карточка будильника в главном списке."""
from datetime import datetime

_UNSET = object()

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel,
                               QSizePolicy, QToolButton, QVBoxLayout)

from ..i18n import t
from ..models import Alarm
from ..scheduler import humanize_next, next_trigger
from .toggle import ToggleSwitch


class AlarmCard(QFrame):
    editRequested = Signal(str)
    deleteRequested = Signal(str)
    enabledChanged = Signal(str, bool)

    def __init__(self, alarm: Alarm, parent=None):
        super().__init__(parent)
        self._alarm = alarm
        # карточка занимает ровно столько высоты, сколько нужно содержимому
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)

        row = QHBoxLayout(self)
        row.setContentsMargins(12, 8, 10, 8)
        row.setSpacing(12)

        # левая колонка: время + следующий запуск
        left = QVBoxLayout()
        left.setSpacing(2)
        self.time_label = QLabel()
        self.next_label = QLabel()
        left.addWidget(self.time_label)
        left.addWidget(self.next_label)
        left.addStretch()
        row.addLayout(left)

        # центральная колонка: название, дни, мета
        center = QVBoxLayout()
        center.setSpacing(4)
        self.name_label = QLabel()
        self.days_label = QLabel()
        self.meta_label = QLabel()
        self.meta_label.setObjectName("metaLabel")
        self.meta_label.setWordWrap(True)  # все параметры видны даже на узком окне
        self.days_label.setWordWrap(True)
        center.addWidget(self.name_label)
        center.addWidget(self.days_label)
        center.addWidget(self.meta_label)
        center.addStretch()
        row.addLayout(center, stretch=1)

        # правая колонка: переключатель + кнопки
        right = QVBoxLayout()
        right.setSpacing(4)
        self.toggle = ToggleSwitch()
        self.toggle.toggled.connect(self._on_toggled)
        buttons = QHBoxLayout()
        buttons.setSpacing(2)
        self.edit_btn = QToolButton(text="✎")
        self.edit_btn.setToolTip(t("card.edit.tooltip"))
        self.edit_btn.clicked.connect(lambda: self.editRequested.emit(self._alarm.id))
        self.delete_btn = QToolButton(text="✕")
        self.delete_btn.setObjectName("dangerBtn")
        self.delete_btn.setToolTip(t("card.delete.tooltip"))
        self.delete_btn.clicked.connect(lambda: self.deleteRequested.emit(self._alarm.id))
        buttons.addWidget(self.edit_btn)
        buttons.addWidget(self.delete_btn)
        right.addWidget(self.toggle, alignment=Qt.AlignmentFlag.AlignRight)
        right.addLayout(buttons)
        right.addStretch()
        row.addLayout(right)

        self.refresh(self._alarm, datetime.now())

    def _on_toggled(self, checked: bool) -> None:
        self.enabledChanged.emit(self._alarm.id, checked)

    def alarm_id(self) -> str:
        return self._alarm.id

    def refresh(self, alarm: Alarm, now: datetime, next_when=_UNSET) -> None:
        self._alarm = alarm
        active = alarm.enabled
        self.setObjectName("card" if active else "cardOff")
        self.style().unpolish(self)
        self.style().polish(self)

        self.time_label.setObjectName("alarmTime" if active else "alarmTimeOff")
        self.name_label.setObjectName("alarmName" if active else "alarmNameOff")
        self.time_label.setText(alarm.time)
        self.name_label.setText(alarm.name)
        self.days_label.setText(alarm.days_title())

        sound_text = t("card.sound", sound=alarm.sound) if alarm.sound else ""
        if alarm.silent:
            sound_text += t("card.no_sound")
        if alarm.notify_only:
            sound_text += t("card.notify_only")
        if alarm.type == "once" and alarm.status == "done":
            sound_text += t("card.done")
        elif alarm.type == "once" and alarm.status == "missed":
            sound_text += t("card.missed")
        self.meta_label.setText(t("card.meta", sound_text=sound_text.strip(),
                                  type=alarm.type_title(), volume=alarm.volume))

        if not active:
            self.next_label.setObjectName("dimLabel")
            self.next_label.setText(t("card.disabled"))
        elif alarm.type == "once" and alarm.status == "done":
            self.next_label.setObjectName("dimLabel")
            self.next_label.setText(t("card.fired"))
        elif alarm.type == "once" and alarm.status == "missed":
            self.next_label.setObjectName("warnLabel")
            self.next_label.setText(t("card.missed_short"))
        else:
            self.next_label.setObjectName("nextLabel")
            if next_when is _UNSET:
                next_when = next_trigger(alarm, now)
            self.next_label.setText(humanize_next(next_when, now))

        for w in (self.time_label, self.name_label, self.next_label):
            w.style().unpolish(w)
            w.style().polish(w)

        self.toggle.blockSignals(True)
        self.toggle.setChecked(active)
        self.toggle.blockSignals(False)
