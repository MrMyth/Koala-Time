"""Движок будильников: фоновая проверка времени, срабатывания и пропуски.

Проверка выполняется каждые 5 секунд и не блокирует интерфейс. На первом тике
уже прошедшие срабатывания обрабатываются согласно missed_policy; на следующих
тиках обычное окно срабатывания применяется независимо от предыдущего тика.
Ошибка сохранения не отменяет сигнал: состояние остаётся в памяти, а запись
повторяется на следующих тиках без повторного срабатывания.
"""
from datetime import datetime, timedelta

from PySide6.QtCore import QObject, QTimer, Signal

from . import scheduler
from .i18n import t
from .logger import get_logger

log = get_logger()

TICK_MS = 5000
NORMAL_WINDOW = timedelta(seconds=65)  # обычное окно срабатывания: минута будильника + запас


class AlarmEngine(QObject):
    """Группа срабатываний: список словарей с данными для окна будильника."""
    fireGroup = Signal(list)

    def __init__(self, alarms_store, config_store, parent=None):
        super().__init__(parent)
        self._alarms = alarms_store
        self._config = config_store
        self._handled = {}   # ключ события "id|ГГГГММДДЧЧММ" -> момент обработки
        self._snoozes = []   # отложенные сигналы (временные задачи, не сохраняются)
        self._last_tick = None  # используется только для распознавания первого тика
        self._save_pending = False
        self._timer = QTimer(self)
        self._timer.setInterval(TICK_MS)
        self._timer.timeout.connect(self._tick)

    # ---------- управление ----------

    def start(self) -> None:
        self._tick()
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def flush(self) -> None:
        if self._save_pending:
            self._save_state()

    def cancel_snoozes(self, alarm_ids=None) -> None:
        if alarm_ids is None:
            self._snoozes.clear()
            return
        cancelled = set(alarm_ids)
        self._snoozes = [task for task in self._snoozes
                         if task.get("alarm_id") not in cancelled]

    def snooze(self, entries: list, minutes: int) -> None:
        """Отложить сигналы: отдельная временная задача, расписание не меняется."""
        when = datetime.now() + timedelta(minutes=minutes)
        for entry in entries:
            task = dict(entry)
            task.update(when=when, missed=False, snoozed=True)
            self._snoozes.append(task)
        log.info(t("log.snoozed"), minutes,
                 t("names.separator").join(e.get("name") or "?" for e in entries))

    # ---------- служебное ----------

    def _grace(self) -> timedelta:
        try:
            return timedelta(minutes=max(1, int(self._config.get("missed_grace_minutes", 15))))
        except (TypeError, ValueError):
            return timedelta(minutes=15)

    def _policy_fire(self) -> bool:
        return self._config.get("missed_policy", "skip") == "fire"

    @staticmethod
    def _key(alarm_id: str, occ: datetime) -> str:
        return f"{alarm_id}|{occ:%Y%m%d%H%M}"

    def _already_fired(self, alarm, occ: datetime) -> bool:
        if not alarm.last_fired:
            return False
        try:
            dt = datetime.fromisoformat(alarm.last_fired)
        except (TypeError, ValueError):
            return False
        return dt.replace(second=0, microsecond=0) == occ

    def _entry(self, alarm, occ: datetime, missed: bool) -> dict:
        return {
            "alarm_id": alarm.id,
            "name": alarm.name,
            "when": occ,
            "sound": alarm.sound,
            "volume": alarm.volume,
            "silent": bool(alarm.silent),
            "notify_only": bool(alarm.notify_only),
            "missed": missed,
            "snoozed": False,
        }

    def _save_state(self) -> None:
        """Сохранить состояние; при ошибке оставить его для повторной попытки."""
        try:
            self._alarms.save()
        except Exception as e:
            self._save_pending = True
            log.error(t("log.state_save_failed"), e)
        else:
            self._save_pending = False

    # ---------- основной цикл ----------

    def _tick(self) -> None:
        now = datetime.now()
        group = []
        changed = False
        first_tick = self._last_tick is None

        # Отложенные сигналы не переживают удаление исходного будильника.
        still = []
        for task in self._snoozes:
            source = self._alarms.get(task.get("alarm_id", ""))
            if source is None:
                continue
            if not source.enabled:
                still.append(task)
                continue
            if task["when"] <= now:
                group.append(dict(task))
            else:
                still.append(task)
        self._snoozes = still

        for alarm in list(self._alarms.alarms):
            try:
                if not alarm.enabled:
                    continue
                if alarm.type == "once" and alarm.status != "active":
                    continue
                occ = scheduler.last_trigger(alarm, now)
                if occ is None:
                    continue
                key = self._key(alarm.id, occ)
                if key in self._handled:
                    continue
                if self._already_fired(alarm, occ):
                    self._handled[key] = now
                    continue

                delta = now - occ
                if not first_tick and delta <= NORMAL_WINDOW:
                    group.append(self._entry(alarm, occ, missed=False))
                elif self._policy_fire() and delta <= self._grace():
                    log.warning(t("log.catch_up"), alarm.name, occ)
                    group.append(self._entry(alarm, occ, missed=True))
                elif alarm.type == "once":
                    alarm.status = "missed"
                    changed = True
                    self._handled[key] = now
                    log.warning(t("log.one_time_missed"), alarm.name, occ)
                else:
                    # давно прошедшее повторяющееся событие — просто не трогаем
                    self._handled[key] = now
            except Exception as e:
                # ошибка одного будильника не останавливает приложение
                log.error(t("log.alarm_error"), e)

        # защита от переполнения ключей
        if len(self._handled) > 512:
            cutoff = now - timedelta(days=2)
            self._handled = {
                key: handled_at for key, handled_at in self._handled.items()
                if handled_at > cutoff
            }

        self._last_tick = now
        state_changed = changed

        if group:
            # Фиксируем обработку до записи и отправки сигнала. Если запись
            # упадёт, _handled и состояние в памяти не допустят дубля.
            for entry in group:
                if entry.get("snoozed"):
                    continue
                occ = entry.get("when")
                if isinstance(occ, datetime):
                    self._handled[self._key(entry.get("alarm_id", ""), occ)] = now
                alarm = self._alarms.get(entry.get("alarm_id", ""))
                if alarm is None:
                    continue
                if alarm.type == "once":
                    alarm.status = "done"
                else:
                    alarm.last_fired = entry["when"].isoformat()
                state_changed = True
            items = [
                t("log.firing.item", name=e.get("name") or "?",
                  time=f"{e['when']:%H:%M}")
                for e in group
            ]
            log.info(t("log.firing"), t("names.separator").join(items))

        if state_changed or self._save_pending:
            self._save_state()

        if group:
            self.fireGroup.emit(group)
