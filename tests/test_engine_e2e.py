"""Реальная E2E-проверка движка: будильник на ближайшую минуту срабатывает один раз.

Запуск: venv/Scripts/python.exe tests/test_engine_e2e.py  (занимает ~1–2 минуты)
Временное хранилище удаляется контекстным менеджером даже при ошибке проверки.
"""
import os
import sys
import tempfile
import time
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    with tempfile.TemporaryDirectory(prefix="koala_test_e2e_") as home:
        os.environ["KOALA_HOME"] = home

        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication

        from app import paths
        from app.engine import AlarmEngine
        from app.models import Alarm
        from app.storage import AlarmsStore, ConfigStore

        app = QApplication.instance() or QApplication([])
        paths.ensure_dirs()
        config = ConfigStore(paths.settings_json())
        alarms = AlarmsStore(paths.alarms_json(), paths.backups_dir())
        alarms.load()

        soon = (datetime.now() + timedelta(minutes=1)).replace(second=0, microsecond=0)
        if (soon - datetime.now()).total_seconds() < 20:
            soon += timedelta(minutes=1)
        alarm = Alarm(name="Тест E2E", type="daily", time=soon.strftime("%H:%M"))
        alarms.alarms = [alarm]
        alarms.save()
        print(f"Будильник установлен на {soon:%H:%M:%S}, сейчас {datetime.now():%H:%M:%S}")

        engine = AlarmEngine(alarms, config)
        fired = []
        engine.fireGroup.connect(lambda group: fired.append(group))
        timer = QTimer()
        deadline = time.monotonic() + 130

        def check():
            if fired:
                entry = fired[0][0]
                print(f"Сработал: «{entry['name']}» в {entry['when']:%H:%M}, missed={entry['missed']}")
                saved = alarms.get(entry["alarm_id"])
                print(f"last_fired сохранён: {saved.last_fired!r}")
                # Пауза внутри той же минуты: повторных срабатываний быть не должно.
                QTimer.singleShot(7000, app.quit)
                timer.stop()
            elif time.monotonic() > deadline:
                print("TIMEOUT: срабатывание не произошло")
                timer.stop()
                app.quit()

        timer.setInterval(500)
        timer.timeout.connect(check)
        try:
            engine.start()
            timer.start()
            app.exec()

            assert fired, "срабатывание не произошло"
            assert len(fired) == 1, \
                f"ожидалось 1 срабатывание, получено {len(fired)} (защита от дублей нарушена)"
            saved = alarms.get(alarm.id)
            assert saved is not None, "будильник исчез из списка после срабатывания"
            assert saved.last_fired, "last_fired не сохранён"

            reloaded = AlarmsStore(paths.alarms_json(), paths.backups_dir())
            reloaded.load()
            persisted = reloaded.get(alarm.id)
            assert persisted is not None and persisted.last_fired == saved.last_fired, \
                "результат срабатывания не перечитан из хранилища"
            print("E2E OK: срабатывание однократное, данные сохраняются.")
        finally:
            timer.stop()
            engine.stop()
            app.processEvents()
            app.shutdown()


if __name__ == "__main__":
    main()
