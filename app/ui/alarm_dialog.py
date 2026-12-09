"""Окно создания и редактирования будильника."""
from datetime import datetime, timedelta

from PySide6.QtCore import QDate, QTime, Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDateEdit, QDialog,
                               QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                               QMessageBox, QPushButton, QSlider, QTimeEdit,
                               QVBoxLayout)

from .. import scheduler
from ..i18n import t
from ..models import WEEKDAY_SHORT, Alarm
from ..paths import list_sounds
from .theme import app_icon

PREVIEW_KEY = "preview"


class AlarmDialog(QDialog):
    def __init__(self, alarm: Alarm = None, sound=None, alarms=None, parent=None):
        super().__init__(parent)
        self._alarm = alarm
        self._sound = sound
        self._alarms = alarms  # список всех будильников — для проверки дубликатов
        self._original_schedule = ((alarm.type, alarm.date, alarm.time)
                                   if alarm is not None else None)
        self._previewing = False
        if self._sound is not None:
            self._sound.playbackError.connect(self._on_playback_error)
        self.setWindowTitle(t("alarmdlg.title.edit" if alarm else "alarmdlg.title.new"))
        self.setWindowIcon(app_icon())
        self.setMinimumWidth(440)
        self.setModal(True)

        root = QVBoxLayout(self)
        root.setSpacing(10)

        # название
        root.addWidget(QLabel(t("alarmdlg.name")))
        self.name_edit = QLineEdit()
        self.name_edit.setMaxLength(100)
        self.name_edit.setPlaceholderText(t("alarmdlg.name.placeholder"))
        root.addWidget(self.name_edit)

        # режим повторения
        root.addWidget(QLabel(t("alarmdlg.repeat")))
        self.type_combo = QComboBox()
        self.type_combo.addItem(t("alarmdlg.repeat.once"), "once")
        self.type_combo.addItem(t("alarmdlg.repeat.daily"), "daily")
        self.type_combo.addItem(t("alarmdlg.repeat.weekly"), "weekly")
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        root.addWidget(self.type_combo)

        # время
        time_row = QHBoxLayout()
        time_col = QVBoxLayout()
        time_col.addWidget(QLabel(t("alarmdlg.time")))
        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm")
        time_col.addWidget(self.time_edit)
        time_row.addLayout(time_col)

        self.date_col = QVBoxLayout()
        self.date_label = QLabel(t("alarmdlg.date"))
        self.date_col.addWidget(self.date_label)
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat(t("date.edit"))
        self.date_col.addWidget(self.date_edit)
        time_row.addLayout(self.date_col)
        time_row.addStretch()
        root.addLayout(time_row)

        # дни недели
        self.days_label = QLabel(t("alarmdlg.days"))
        root.addWidget(self.days_label)
        days_row = QHBoxLayout()
        days_row.setSpacing(6)
        self.day_buttons = []
        for i, name in enumerate(WEEKDAY_SHORT):
            btn = QPushButton(t(name))
            btn.setObjectName("dayChip")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            days_row.addWidget(btn)
            self.day_buttons.append(btn)
        root.addLayout(days_row)

        # звук
        root.addWidget(QLabel(t("alarmdlg.sound")))
        sound_row = QHBoxLayout()
        self.sound_combo = QComboBox()
        self.sound_combo.currentIndexChanged.connect(self._on_sound_changed)
        sound_row.addWidget(self.sound_combo, stretch=1)
        self.preview_btn = QPushButton(t("alarmdlg.preview"))
        self.preview_btn.setToolTip(t("alarmdlg.preview.tooltip"))
        self.preview_btn.clicked.connect(self._on_preview)
        sound_row.addWidget(self.preview_btn)
        root.addLayout(sound_row)

        # громкость
        vol_row = QHBoxLayout()
        vol_row.addWidget(QLabel(t("alarmdlg.volume")))
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(1, 100)
        self.volume_label = QLabel(t("alarmdlg.volume.value", volume=70))
        self.volume_label.setMinimumWidth(44)
        self.volume_slider.valueChanged.connect(self._on_volume_changed)
        vol_row.addWidget(self.volume_slider, stretch=1)
        vol_row.addWidget(self.volume_label)
        root.addLayout(vol_row)

        # режимы оповещения
        notif_group = QGroupBox(t("alarmdlg.notify_group"))
        notif_lay = QVBoxLayout(notif_group)
        self.silent_check = QCheckBox(t("alarmdlg.silent"))
        self.notify_check = QCheckBox(t("alarmdlg.notify_only"))
        self.notify_check.setToolTip(t("alarmdlg.notify_only.tooltip"))
        notif_lay.addWidget(self.silent_check)
        notif_lay.addWidget(self.notify_check)
        hint = QLabel(t("alarmdlg.silent_hint"))
        hint.setObjectName("noteLabel")
        notif_lay.addWidget(hint)
        root.addWidget(notif_group)

        root.addStretch()

        # кнопки
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel_btn = QPushButton(t("common.cancel"))
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton(t("common.save"))
        save_btn.setObjectName("primaryButton")
        save_btn.setDefault(True)
        save_btn.clicked.connect(self._on_save)
        buttons.addWidget(cancel_btn)
        buttons.addWidget(save_btn)
        root.addLayout(buttons)

        self._fill()
        self._on_type_changed()

    # ---------- заполнение ----------

    def _fill(self) -> None:
        # доступные звуки
        self._reload_sounds()

        a = self._alarm
        if a is None:
            soon = datetime.now().replace(second=0, microsecond=0) + timedelta(minutes=5)
            soon = soon + timedelta(minutes=(5 - soon.minute % 5) % 5)
            self.time_edit.setTime(QTime(soon.hour, soon.minute))
            self.date_edit.setDate(QDate.currentDate())
            self.name_edit.setText("")
            self.volume_slider.setValue(70)
            self.silent_check.setChecked(False)
            self.notify_check.setChecked(False)
            return

        self.name_edit.setText(a.name)
        h, m = a.time.split(":")
        self.time_edit.setTime(QTime(int(h), int(m)))
        if a.date:
            d = QDate.fromString(a.date, "yyyy-MM-dd")
            self.date_edit.setDate(d if d.isValid() else QDate.currentDate())
        else:
            self.date_edit.setDate(QDate.currentDate())
        index = self.type_combo.findData(a.type)
        self.type_combo.setCurrentIndex(index if index >= 0 else 1)
        for i, btn in enumerate(self.day_buttons):
            btn.setChecked(i in a.days)
        self.volume_slider.setValue(a.volume)
        self.silent_check.setChecked(bool(a.silent))
        self.notify_check.setChecked(bool(a.notify_only))
        idx = self.sound_combo.findData(a.sound or "")
        self.sound_combo.setCurrentIndex(idx if idx >= 0 else 0)

    def _reload_sounds(self) -> None:
        current = self.sound_combo.currentData()
        if current is None and self._alarm is not None:
            current = self._alarm.sound or ""
        self.sound_combo.blockSignals(True)
        self.sound_combo.clear()
        self.sound_combo.addItem(t("alarmdlg.sound_none"), "")
        sounds = list_sounds()
        for s in sounds:
            self.sound_combo.addItem(s, s)
        if current:
            idx = self.sound_combo.findData(current)
            if idx < 0:
                self.sound_combo.addItem(t("alarmdlg.sound_missing", sound=current), current)
                idx = self.sound_combo.count() - 1
            self.sound_combo.setCurrentIndex(idx)
        elif self._alarm is None and sounds:
            self.sound_combo.setCurrentIndex(1)
        else:
            self.sound_combo.setCurrentIndex(0)
        if not sounds:
            hint_index = self.sound_combo.count()
            self.sound_combo.addItem(t("alarmdlg.sounds_empty"))
            item = self.sound_combo.model().item(hint_index)
            if item is not None:
                item.setEnabled(False)
        self.sound_combo.blockSignals(False)

    def _on_type_changed(self, *_args) -> None:
        mode = self.type_combo.currentData()
        is_once = mode == "once"
        is_weekly = mode == "weekly"
        self.date_label.setVisible(is_once)
        self.date_edit.setVisible(is_once)
        self.days_label.setVisible(is_weekly)
        for btn in self.day_buttons:
            btn.setVisible(is_weekly)

    # ---------- прослушивание ----------

    def _stop_preview(self) -> None:
        self._previewing = False
        if self._sound is not None:
            self._sound.stop(PREVIEW_KEY)
        self.preview_btn.setText(t("alarmdlg.preview"))

    def _on_volume_changed(self, volume: int) -> None:
        self.volume_label.setText(t("alarmdlg.volume.value", volume=volume))
        if self._previewing and self._sound is not None:
            self._sound.set_volume(PREVIEW_KEY, volume)

    def _on_sound_changed(self, *_args) -> None:
        if self._previewing:
            self._start_preview()

    def _start_preview(self) -> None:
        if self._sound is None:
            return
        filename = self.sound_combo.currentData()
        if not filename:
            self._stop_preview()
            return
        self._previewing = True
        if self._sound.play(PREVIEW_KEY, filename, self.volume_slider.value()):
            self.preview_btn.setText(t("alarmdlg.preview.stop"))
        else:
            self._previewing = False
            self.preview_btn.setText(t("alarmdlg.preview"))

    def _on_preview(self) -> None:
        if self._sound is None:
            return
        if self._previewing:
            self._stop_preview()
            return
        filename = self.sound_combo.currentData()
        if not filename:
            QMessageBox.information(self, t("alarmdlg.preview.title"),
                                    t("alarmdlg.preview.body"))
            return
        self._start_preview()

    def _on_playback_error(self, key: str, _filename: str) -> None:
        if key != PREVIEW_KEY or not self._previewing:
            return
        self._previewing = False
        self.preview_btn.setText(t("alarmdlg.preview"))
        QMessageBox.warning(self, t("alarmdlg.preview.title"),
                            t("alarmdlg.preview.error"))

    # ---------- сохранение ----------

    def _selected_days(self) -> list:
        return [i for i, b in enumerate(self.day_buttons) if b.isChecked()]

    def build_alarm(self) -> Alarm:
        alarm = Alarm()
        self._write_into(alarm, fresh_once=True)
        return alarm

    def apply_to(self, alarm: Alarm) -> None:
        original = self._original_schedule or (alarm.type, alarm.date, alarm.time)
        alarm_type = self.type_combo.currentData()
        schedule = (alarm_type,
                    self._date_iso() if alarm_type == "once" else "",
                    self._time_str())
        fresh_once = alarm_type == "once" and schedule != original
        self._write_into(alarm, fresh_once=fresh_once)

    def _time_str(self) -> str:
        value = self.time_edit.time()
        return f"{value.hour():02d}:{value.minute():02d}"

    def _date_iso(self) -> str:
        d = self.date_edit.date()
        return f"{d.year():04d}-{d.month():02d}-{d.day():02d}"

    def _write_into(self, alarm: Alarm, fresh_once: bool) -> None:
        alarm_name = self.name_edit.text().strip()
        alarm.name = (alarm_name or t("alarmdlg.default_name", time=self._time_str()))[:100]
        alarm.type = self.type_combo.currentData()
        alarm.time = self._time_str()
        alarm.date = self._date_iso() if alarm.type == "once" else ""
        alarm.days = self._selected_days() if alarm.type == "weekly" else []
        alarm.sound = self.sound_combo.currentData() or ""
        alarm.volume = self.volume_slider.value()
        alarm.silent = self.silent_check.isChecked()
        alarm.notify_only = self.notify_check.isChecked()
        if alarm.type == "once" and fresh_once:
            # будильник перезапланирован — сбрасываем статус
            alarm.status = "active"
            alarm.last_fired = ""

    def _check_duplicate(self) -> bool:
        """Мягкая проверка на дубликаты: предупреждаем, но решение за пользователем
        (одновременные будильники могут быть намеренными, например с разными звуками)."""
        if self._alarms is None:
            return True
        candidate = Alarm()
        self._write_into(candidate, fresh_once=False)
        for other in self._alarms.alarms:
            if self._alarm and other.id == self._alarm.id:
                continue  # сам себя не сравниваем
            if scheduler.alarms_conflict(candidate, other):
                answer = QMessageBox.question(
                    self, t("alarmdlg.duplicate.title"),
                    t("alarmdlg.duplicate.body", name=other.name,
                      time=other.time, days=other.days_title()),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return False
                break  # предупреждаем один раз
        return True

    def _on_save(self) -> None:
        if self.type_combo.currentData() == "weekly" and not self._selected_days():
            QMessageBox.warning(self, t("alarmdlg.days_warn.title"),
                                t("alarmdlg.days_warn.body"))
            return
        if not self._check_duplicate():
            return
        self._stop_preview()
        selected_when = datetime.strptime(
            self._date_iso() + " " + self._time_str(), "%Y-%m-%d %H:%M")
        if self.type_combo.currentData() == "once" and selected_when < datetime.now():
            answer = QMessageBox.question(
                self, t("alarmdlg.past.title"), t("alarmdlg.past.body"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        self.accept()

    def closeEvent(self, event) -> None:
        self._stop_preview()
        super().closeEvent(event)
