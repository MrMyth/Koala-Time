"""Проверки движка на управляемых часах: пропуски, пробуждение, snooze и pending.

Запуск: venv/Scripts/python.exe tests/test_engine_missed.py
Реальные ожидания и доступ к пользовательскому хранилищу не используются.
"""
import os
import sys
import tempfile
from datetime import datetime, timedelta
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Clock(datetime):
    """Подмена datetime только в app.engine; scheduler продолжает работать обычно."""

    current = datetime(2026, 11, 18, 9, 0)

    @classmethod
    def now(cls, tz=None):
        if tz is None:
            return cls.current
        return cls.current.replace(tzinfo=tz)


def main():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    with tempfile.TemporaryDirectory(prefix="koala_test_missed_") as home:
        os.environ["KOALA_HOME"] = home

        from PySide6.QtWidgets import QApplication

        from app import engine as engine_module, paths
        from app.engine import AlarmEngine
        from app.models import Alarm
        from app.storage import AlarmsStore, ConfigStore

        qt_app = QApplication.instance() or QApplication([])
        paths.ensure_dirs()
        config = ConfigStore(paths.settings_json())
        alarms = AlarmsStore(paths.alarms_json(), paths.backups_dir())
        alarms.load()
        engines = []

        def make_engine(policy, grace):
            config.set_many({"missed_policy": policy, "missed_grace_minutes": grace})
            eng = AlarmEngine(alarms, config)
            fired = []
            eng.fireGroup.connect(lambda group: fired.append([dict(e) for e in group]))
            engines.append(eng)
            return eng, fired

        try:
            with patch.object(engine_module, "datetime", Clock):
                # 1. Первый тик до события, затем скачок времени на четыре минуты:
                # событие должно догнаться ровно один раз с missed=True.
                Clock.current = datetime(2026, 11, 18, 9, 8)
                wake_alarm = Alarm(name="Догон после сна", type="daily", time="09:10")
                alarms.alarms = [wake_alarm]
                eng, fired = make_engine("fire", 120)
                eng._tick()
                assert fired == [], "до события будильник не должен срабатывать"

                Clock.current = datetime(2026, 11, 18, 9, 12)
                eng._tick()
                assert len(fired) == 1, f"ожидался один догон, получено: {fired}"
                assert fired[0][0]["missed"] is True
                assert fired[0][0]["when"] == datetime(2026, 11, 18, 9, 10)
                assert wake_alarm.last_fired == "2026-11-18T09:10:00"

                Clock.current += timedelta(seconds=1)
                eng._tick()
                assert len(fired) == 1, "обработанное событие не должно дублироваться"
                print("ok 1: первый тик до события, скачок на 4 минуты и один догон")

                # 2. На первом тике в 09:01:00 событие 09:00 является пропущенным.
                # При политике skip оно должно быть отмечено без fireGroup.
                Clock.current = datetime(2026, 11, 18, 9, 1)
                startup_alarm = Alarm(
                    name="Пропуск при старте", type="once",
                    date="2026-11-18", time="09:00",
                )
                alarms.alarms = [startup_alarm]
                eng, fired = make_engine("skip", 15)
                eng._tick()
                assert fired == [], "startup skip не сработал на границе минуты"
                assert startup_alarm.status == "missed"
                assert not startup_alarm.last_fired

                Clock.current = datetime(2026, 11, 18, 9, 1, 30)
                eng._tick()
                assert fired == [], "пропущенное при старте событие ожило на следующем тике"
                print("ok 2: startup skip на 09:01:00")

                # 3. Включение уже существующего будильника на текущую минуту
                # после установки baseline остаётся обычным, а не пропущенным тиком.
                Clock.current = datetime(2026, 11, 18, 9, 20)
                enabled_alarm = Alarm(
                    name="Включён сейчас", type="daily", time="09:20", enabled=False,
                )
                alarms.alarms = [enabled_alarm]
                eng, fired = make_engine("fire", 120)
                eng._tick()
                assert fired == []

                enabled_alarm.enabled = True
                Clock.current = datetime(2026, 11, 18, 9, 20, 30)
                eng._tick()
                assert len(fired) == 1, "будильник текущей минуты не сработал после включения"
                assert fired[0][0]["missed"] is False
                assert fired[0][0]["when"] == datetime(2026, 11, 18, 9, 20)
                print("ok 3: включение будильника на текущую минуту")

                # 4. Snooze обязан переносить оба флага способа оповещения.
                Clock.current = datetime(2026, 11, 18, 9, 30)
                alarms.alarms = [Alarm(id="snooze-source", name="Источник", type="daily",
                                       time="23:00", sound="", silent=True, notify_only=True)]
                eng, fired = make_engine("skip", 15)
                entry = {
                    "alarm_id": "snooze-source", "name": "Отложенный",
                    "sound": "test.wav", "volume": 50,
                    "silent": True, "notify_only": True,
                }
                eng.snooze([entry], 1)
                Clock.current = datetime(2026, 11, 18, 9, 31, 1)
                eng._tick()
                assert len(fired) == 1, "отложенный сигнал не сработал"
                snoozed = fired[0][0]
                assert snoozed["snoozed"] is True
                assert snoozed["silent"] is True
                assert snoozed["notify_only"] is True
                eng._tick()
                assert len(fired) == 1, "snooze не должен дублироваться"
                print("ok 4: snooze сохраняет silent/notify_only")

                # 4a. Удалённый источник не должен оставлять отложенный сигнал.
                Clock.current = datetime(2026, 11, 18, 9, 35)
                source = Alarm(id="deleted-source", name="Удалённый", type="daily", time="09:35")
                alarms.alarms = [source]
                fired.clear()
                eng.snooze([eng._entry(source, Clock.current, missed=False)], 1)
                alarms.alarms = []
                Clock.current = datetime(2026, 11, 18, 9, 36, 1)
                eng._tick()
                assert fired == [], "snooze удалённого будильника всё равно сработал"
                eng.cancel_snoozes()
                print("ok 4a: snooze не переживает удаление источника")

                # 5. Ошибка сохранения не отменяет доставку группы UI: состояние
                # остаётся в памяти, а следующий тик успешно повторяет запись без дубля.
                Clock.current = datetime(2026, 11, 18, 9, 40, 30)
                pending_alarm = Alarm(
                    name="Повтор после ошибки", type="once",
                    date="2026-11-18", time="09:40",
                )
                alarms.alarms = [pending_alarm]
                config.set_many({"missed_policy": "fire", "missed_grace_minutes": 120})
                eng = AlarmEngine(alarms, config)
                engines.append(eng)
                fired = []
                save_calls = []
                original_save = alarms.save

                def record_group(group):
                    fired.append([dict(e) for e in group])

                def flaky_save():
                    save_calls.append(1)
                    if len(save_calls) == 1:
                        raise OSError("simulated disk error")
                    original_save()

                eng.fireGroup.connect(record_group)
                with patch.object(alarms, "save", side_effect=flaky_save):
                    eng._tick()
                    assert len(save_calls) == 1, "ошибка записи не была обработана одним тиком"
                    assert len(fired) == 1, "fireGroup потерян при ошибке сохранения"
                    assert pending_alarm.status == "done", "обработанное состояние потеряно в памяти"
                    assert alarms.get(pending_alarm.id) is pending_alarm

                    Clock.current = datetime(2026, 11, 18, 9, 40, 35)
                    eng._tick()

                assert len(save_calls) == 2, "отложенная запись не повторена на следующем тике"
                assert len(fired) == 1, "повторная запись создала дубль fireGroup"
                assert fired[0][0]["alarm_id"] == pending_alarm.id
                assert pending_alarm.status == "done"
                reloaded = AlarmsStore(paths.alarms_json(), paths.backups_dir())
                reloaded.load()
                persisted = reloaded.get(pending_alarm.id)
                assert persisted is not None and persisted.status == "done", \
                    "повторная запись не сохранила обработанное состояние"
                with patch.object(alarms, "save") as save:
                    eng.flush()
                    save.assert_not_called()
                print("ok 5: fireGroup при ошибке save и успешная повторная запись без дубля")
        finally:
            for eng in engines:
                eng.stop()
            qt_app.processEvents()

    print("ВСЕ ПРОВЕРКИ ДВИЖКА ПРОЙДЕНЫ")


if __name__ == "__main__":
    main()
