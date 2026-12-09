"""Главное окно: список будильников, добавление, настройка, тихий режим."""
import copy
from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QMainWindow,
                               QMessageBox, QPushButton, QScrollArea, QVBoxLayout,
                               QWidget)

from .. import scheduler
from ..i18n import t
from ..logger import get_logger
from .alarm_dialog import AlarmDialog
from .ring_window import RingWindow
from .theme import app_icon
from .widgets import AlarmCard

log = get_logger()


class MainWindow(QMainWindow):
    def __init__(self, alarms, config, engine, sound, parent=None):
        super().__init__(parent)
        self._alarms = alarms
        self._config = config
        self._engine = engine
        self._sound = sound
        self._tray = None
        self._rings = {}
        self._cards = {}
        self._notify_sounds = {}  # alarm_id -> active notify:<gid> keys
        self._ring_seq = 0
        self._tray_hint_shown = False
        self._sound.playbackError.connect(self._on_playback_error)

        self.setWindowTitle(t("app.name"))
        self.setWindowIcon(app_icon())
        self.setMinimumSize(470, 540)
        self.resize(540, 680)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(8)

        # --- заголовок ---
        header = QHBoxLayout()
        icon_label = QLabel()
        icon_label.setPixmap(app_icon().pixmap(40, 40))
        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        title_col.addWidget(self._styled(QLabel(t("app.name")), "headerTitle"))
        title_col.addWidget(self._styled(QLabel(t("header.subtitle")), "headerSub"))
        header.addWidget(icon_label)
        header.addSpacing(8)
        header.addLayout(title_col)
        header.addStretch()

        self.silent_btn = QPushButton(t("btn.silent"))
        self.silent_btn.setCheckable(True)
        self.silent_btn.setToolTip(t("btn.silent.tooltip"))
        self.silent_btn.toggled.connect(self.set_silent)
        header.addWidget(self.silent_btn)

        settings_btn = QPushButton(t("btn.settings"))
        settings_btn.setToolTip(t("btn.settings.tooltip"))
        settings_btn.clicked.connect(self.open_settings)
        header.addWidget(settings_btn)
        root.addLayout(header)

        self.caption = QLabel()
        self.caption.setObjectName("nextCaption")
        root.addWidget(self.caption)

        # --- список будильников ---
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.host = QWidget()
        self.host.setObjectName("listHost")
        self.cards_layout = QVBoxLayout(self.host)
        self.cards_layout.setContentsMargins(0, 0, 4, 0)
        self.cards_layout.setSpacing(8)
        self.cards_layout.addStretch()
        self._empty_label = QLabel(t("empty.list"))
        self._empty_label.setObjectName("dimLabel")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll.setWidget(self.host)
        root.addWidget(self.scroll, stretch=1)

        # --- кнопка добавления ---
        self.add_btn = QPushButton(t("btn.add"))
        self.add_btn.setObjectName("primaryButton")
        self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_btn.clicked.connect(self.add_alarm)
        root.addWidget(self.add_btn)

        self._refresh_timer = QTimer(self)
        self._refresh_timer.setInterval(30_000)
        self._refresh_timer.timeout.connect(self._refresh_dynamic)

        self.rebuild()
        self._refresh_dynamic()
        self.apply_silent_mode(bool(self._config.get("silent_mode")))
        self._refresh_timer.start()

    # ---------- вспомогательное ----------

    @staticmethod
    def _styled(widget: QLabel, object_name: str) -> QLabel:
        widget.setObjectName(object_name)
        return widget

    def set_tray(self, tray) -> None:
        self._tray = tray

    def _tray_available(self) -> bool:
        return self._tray is not None and bool(getattr(self._tray, "available", False))

    def _alarms_save_failed(self, error: Exception) -> None:
        log.error(t("log.state_save_failed"), error)
        QMessageBox.warning(self, t("alarms.save_fail.title"),
                            t("alarms.save_fail.body"))

    def show_from_tray(self) -> None:
        self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()

    def on_second_instance_show(self) -> None:
        """Попытка запуска второго экземпляра: показываем окно работающей копии
        и объясняем в уведомлении, что приложение уже работает."""
        log.info(t("log.second_instance"))
        self.show_from_tray()
        if self._tray:
            self._tray.notify(t("app.name"), t("notify.already_running"))

    def set_silent(self, value: bool) -> None:
        value = bool(value)
        try:
            self._config.set("silent_mode", value)
        except OSError as e:
            log.error(t("log.settings_save_failed"), e)
            self.apply_silent_mode(bool(self._config.get("silent_mode")))
            QMessageBox.warning(self, t("settings.save_fail.title"),
                                t("settings.save_fail.body"))
            return
        self.apply_silent_mode(value)

    def apply_silent_mode(self, value: bool) -> None:
        value = bool(value)
        if value:
            self._sound.stop_all()
            self._notify_sounds.clear()
        self._sync_silent_ui()
        if self._tray:
            self._tray.sync_silent(value)
        for ring in list(self._rings.values()):
            ring.set_silent(value)

    def _sync_silent_ui(self) -> None:
        self.silent_btn.blockSignals(True)
        self.silent_btn.setChecked(bool(self._config.get("silent_mode")))
        self.silent_btn.blockSignals(False)

    # ---------- список ----------

    def _card_for(self, alarm_id: str):
        return self._cards.get(alarm_id)

    def rebuild(self) -> None:
        """Перестраивает список, переиспользуя существующие карточки."""
        now = datetime.now()
        next_by_id = {a.id: scheduler.next_trigger(a, now) for a in self._alarms.alarms}
        alarms = sorted(
            self._alarms.alarms,
            key=lambda a: (not a.enabled, next_by_id.get(a.id) or datetime.max),
        )

        active_ids = {a.id for a in alarms}
        widgets = []
        for alarm in alarms:
            card = self._cards.get(alarm.id)
            if card is None:
                card = AlarmCard(alarm)
                card.editRequested.connect(self.edit_alarm)
                card.deleteRequested.connect(self.delete_alarm)
                card.enabledChanged.connect(self._on_toggle)
                self._cards[alarm.id] = card
            widgets.append(card)

        if not widgets:
            widgets.append(self._empty_label)

        # удаляем карточки с исчезнувших будильников; остальные временно скрываем,
        # чтобы «пустая» надпись не осталась на экране после появления будильников
        for i in range(self.cards_layout.count() - 1, -1, -1):
            w = self.cards_layout.itemAt(i).widget()
            if isinstance(w, AlarmCard) and w.alarm_id() not in active_ids:
                self.cards_layout.takeAt(i)
                self._cards.pop(w.alarm_id(), None)
                w.deleteLater()
            elif w is not None:
                w.hide()

        while self.cards_layout.count():
            self.cards_layout.takeAt(0)
        for widget in widgets:
            self.cards_layout.addWidget(widget)
            widget.show()
        self.cards_layout.addStretch()

        self._refresh_dynamic(now=now, next_by_id=next_by_id)

    def _refresh_dynamic(self, now: datetime | None = None, next_by_id: dict | None = None) -> None:
        now = datetime.now() if now is None else now
        if next_by_id is None:
            next_by_id = {a.id: scheduler.next_trigger(a, now) for a in self._alarms.alarms}
        for i in range(self.cards_layout.count()):
            card = self.cards_layout.itemAt(i).widget()
            if isinstance(card, AlarmCard):
                alarm = self._alarms.get(card.alarm_id())
                if alarm:
                    card.refresh(alarm, now, next_when=next_by_id.get(alarm.id))
        self._update_caption(now, next_by_id)

    def _update_caption(self, now: datetime, next_by_id: dict | None = None) -> None:
        if next_by_id is None:
            next_by_id = {a.id: scheduler.next_trigger(a, now) for a in self._alarms.alarms}
        best, best_alarm = None, None
        for a in self._alarms.alarms:
            nt = next_by_id.get(a.id)
            if nt and (best is None or nt < best):
                best, best_alarm = nt, a
        if best is None:
            self.caption.setText(t("caption.no_active"))
        else:
            self.caption.setText(t("caption.next", name=best_alarm.name,
                                   when=scheduler.humanize_next(best, now)))

    # ---------- действия с будильниками ----------

    def add_alarm(self) -> None:
        dlg = AlarmDialog(parent=self, sound=self._sound, alarms=self._alarms)
        try:
            if dlg.exec():
                alarm = dlg.build_alarm()
                try:
                    self._alarms.add(alarm)
                except (OSError, ValueError) as e:
                    self._alarms_save_failed(e)
                    return
                log.info(t("log.alarm_created"), alarm.name, alarm.type_title(), alarm.time)
                self.rebuild()
        finally:
            dlg.deleteLater()

    def edit_alarm(self, alarm_id: str) -> None:
        alarm = self._alarms.get(alarm_id)
        if not alarm:
            return
        dlg = AlarmDialog(alarm=alarm, parent=self, sound=self._sound, alarms=self._alarms)
        try:
            if dlg.exec():
                candidate = copy.deepcopy(alarm)
                dlg.apply_to(candidate)
                try:
                    self._alarms.update(candidate)
                except (OSError, ValueError) as e:
                    self._alarms_save_failed(e)
                    return
                log.info(t("log.alarm_changed"), candidate.name)
                self.rebuild()
        finally:
            dlg.deleteLater()

    def delete_alarm(self, alarm_id: str) -> None:
        alarm = self._alarms.get(alarm_id)
        if not alarm:
            return
        answer = QMessageBox.question(
            self, t("delete.title"),
            t("delete.question", name=alarm.name, time=alarm.time),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            try:
                self._alarms.remove(alarm_id)
            except (OSError, ValueError) as e:
                self._alarms_save_failed(e)
                return
            self._engine.cancel_snoozes({alarm_id})
            self._remove_alarm_from_rings(alarm_id)
            log.info(t("log.alarm_deleted"), alarm.name)
            self.rebuild()

    def _on_toggle(self, alarm_id: str, checked: bool) -> None:
        alarm = self._alarms.get(alarm_id)
        if not alarm:
            return
        candidate = copy.deepcopy(alarm)
        candidate.enabled = bool(checked)
        try:
            self._alarms.update(candidate)
        except (OSError, ValueError) as e:
            self._alarms_save_failed(e)
            self.rebuild()
            return
        if not checked:
            self._engine.cancel_snoozes({alarm_id})
            self._remove_alarm_from_rings(alarm_id)
        log.info(t("log.alarm_state"), candidate.name,
                 t("log.alarm_enabled") if checked else t("log.alarm_disabled"))
        self.rebuild()

    def reload_alarms(self) -> bool:
        """Перечитать файл будильников (после импорта/сброса)."""
        try:
            self._alarms.load()
        except OSError as e:
            log.error(t("log.file_read_error"), self._alarms._store.path, e)
            QMessageBox.critical(self, t("recovery.title"), t("recovery.read_error"))
            return False
        self._engine.cancel_snoozes()
        active_ids = {alarm.id for alarm in self._alarms.alarms}
        triggered_ids = set(self._notify_sounds)
        for ring in list(self._rings.values()):
            triggered_ids.update(ring.alarm_ids())
        for alarm_id in triggered_ids - active_ids:
            self._remove_alarm_from_rings(alarm_id)
        self.rebuild()
        return True

    def reload_settings(self) -> bool:
        try:
            self._config.load()
        except OSError as e:
            log.error(t("log.settings_save_failed"), e)
            QMessageBox.warning(self, t("settings.save_fail.title"),
                                t("settings.save_fail.body"))
            return False
        self.apply_silent_mode(bool(self._config.get("silent_mode")))
        self.rebuild()
        return True

    # ---------- настройки ----------

    def open_settings(self) -> None:
        from .settings_dialog import SettingsDialog
        dlg = SettingsDialog(self._config, self._alarms, self, parent=self)
        try:
            dlg.exec()
        finally:
            dlg.deleteLater()
        self.apply_silent_mode(bool(self._config.get("silent_mode")))
        self.rebuild()

    # ---------- срабатывания ----------

    def on_fire_group(self, group: list) -> None:
        if not group:
            return
        window_entries = []
        for entry in group:
            if entry.get("notify_only") and self._tray is not None and self._notify_alarm(entry):
                continue
            window_entries.append(entry)

        if window_entries:
            gid = f"ring:{self._ring_seq}"
            self._ring_seq += 1
            window_silent, sound_entry, sound_on = self._play_entries_sound(gid, window_entries)
            ring = RingWindow(
                window_entries, silent=window_silent,
                sound_error=sound_entry is not None and not sound_on,
                on_snooze=self._on_snooze,
            )
            ring.closed.connect(lambda: self._on_ring_closed(gid))
            self._rings[gid] = ring
            ring.show()
            ring.raise_()

    def _play_entries_sound(self, gid: str, entries: list) -> tuple:
        global_silent = bool(self._config.get("silent_mode"))
        window_silent = global_silent or all(bool(e.get("silent")) for e in entries)
        sound_entry = None
        if not window_silent:
            candidates = [e for e in entries if not e.get("silent") and e.get("sound")]
            if candidates:
                sound_entry = max(candidates, key=lambda e: e.get("volume", 70))

        sound_on = False
        if sound_entry is not None:
            sound_on = self._sound.play(
                gid, sound_entry.get("sound", ""), sound_entry.get("volume", 70))
            if not sound_on:
                log.warning(t("log.sound_failed"), sound_entry.get("name", "?"))
        return window_silent, sound_entry, sound_on

    def _restart_ring_sound(self, gid: str, ring: RingWindow) -> None:
        if ring.is_empty():
            return
        window_silent, sound_entry, sound_on = self._play_entries_sound(gid, ring.entries())
        ring.set_silent(window_silent)
        ring.set_sound_error(sound_entry is not None and not sound_on)

    def _finish_notify_sound(self, alarm_id: str, gid: str) -> None:
        self._sound.stop(gid)
        keys = self._notify_sounds.get(alarm_id, [])
        if gid in keys:
            keys.remove(gid)
        if not keys:
            self._notify_sounds.pop(alarm_id, None)

    def _stop_notify_sound(self, alarm_id: str) -> None:
        for gid in self._notify_sounds.pop(alarm_id, []):
            self._sound.stop(gid)

    def _remove_alarm_from_rings(self, alarm_id: str) -> None:
        self._stop_notify_sound(alarm_id)
        for gid, ring in list(self._rings.items()):
            if not ring.contains_alarm(alarm_id):
                continue
            ring.remove_alarm(alarm_id)
            if ring.is_empty():
                ring.close()
            else:
                self._sound.stop(gid)
                self._restart_ring_sound(gid, ring)

    def _notify_alarm(self, entry: dict) -> bool:
        """Будильник в режиме «без окна»: системное уведомление с названием и временем."""
        self._ring_seq += 1
        gid = f"notify:{self._ring_seq}"
        silent = bool(self._config.get("silent_mode")) or bool(entry.get("silent"))
        when = entry.get("when") or datetime.now()
        name = entry.get("name") or t("ring.name_default")

        parts = []
        if entry.get("missed"):
            parts.append(t("notify.missed"))
        if entry.get("snoozed"):
            parts.append(t("notify.snoozed"))
        parts.append(f"{when:%H:%M}")
        parts.append(t("date.full", day=when.day, month=t(f"month.{when.month}"), year=when.year))
        text = t("names.separator").join(parts)
        if silent or not entry.get("sound"):
            text += t("notify.without_sound")

        if not self._tray.notify(t("notify.alarm.title", name=name), text):
            return False
        if not silent and entry.get("sound"):
            # Звук прозвучит ограниченно: окна с кнопкой остановки нет.
            if self._sound.play(gid, entry.get("sound", ""), entry.get("volume", 70), loops=3):
                alarm_id = entry.get("alarm_id", "")
                self._notify_sounds.setdefault(alarm_id, []).append(gid)
                QTimer.singleShot(
                    30_000,
                    lambda gid=gid, alarm_id=alarm_id: self._finish_notify_sound(alarm_id, gid),
                )
        log.info(t("log.notify"), name, when)
        return True

    def _on_playback_error(self, key: str, filename: str) -> None:
        if key.startswith("ring:"):
            ring = self._rings.get(key)
            if ring is not None:
                ring.set_sound_error(True)
        elif key.startswith("notify:") and self._tray is not None:
            if getattr(self._tray, "can_notify", False):
                self._tray.notify(
                    t("notify.sound_error.title"),
                    t("notify.sound_error.body", sound=filename or t("common.none")),
                )

    def _on_ring_closed(self, gid: str) -> None:
        self._sound.stop(gid)
        self._rings.pop(gid, None)
        self.rebuild()

    def _on_snooze(self, group: list, minutes: int) -> None:
        self._engine.snooze(group, minutes)
        if self._tray:
            separator = t("names.separator")
            names = separator.join(t("name.quoted", name=e.get("name") or "?") for e in group)
            self._tray.notify(t("notify.snooze.title"),
                              t("notify.snooze.body", names=names, minutes=minutes))

    # ---------- закрытие окна ----------

    def closeEvent(self, event) -> None:
        if self._config.get("close_action") == "tray" and self._tray_available():
            event.ignore()
            self.hide()
            if not self._tray_hint_shown:
                self._tray.notify(t("app.name"), t("notify.tray_hint"))
                self._tray_hint_shown = True
            log.info(t("log.minimized"))
        else:
            if self._config.get("close_action") == "tray":
                log.warning(t("log.tray_missing_exit"))
            log.info(t("log.window_closed"))
            event.accept()
            QApplication.quit()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if (event.type() == event.Type.WindowStateChange
                and self.windowState() & Qt.WindowState.WindowMinimized
                and self._config.get("close_action") == "tray"
                and self._tray_available()):
            QTimer.singleShot(0, self.hide)
