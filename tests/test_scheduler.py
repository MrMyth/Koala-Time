"""Проверки логики расписания (без Qt). Запуск: venv/Scripts/python.exe tests/test_scheduler.py"""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.i18n import language, set_language, t
from app.models import Alarm
from app.scheduler import alarms_conflict, humanize_next, last_trigger, next_trigger

# среда, 18.11.2026, 10:00
NOW = datetime(2026, 11, 18, 10, 0)
assert NOW.weekday() == 2, "контрольная дата должна быть средой"


def alarm(**kw) -> Alarm:
    base = dict(type="daily", time="09:00", enabled=True, status="active")
    base.update(kw)
    return Alarm(**base)


def check(title, actual, expected):
    assert actual == expected, f"{title}: получено {actual!r}, ожидалось {expected!r}"
    print(f"  ok: {title}")


# --- разовые будильники ---
a = alarm(type="once", date="2026-11-20", time="07:30")
check("разовый в будущем", next_trigger(a, NOW), datetime(2026, 11, 20, 7, 30))
check("разовый в прошлом: next=None", next_trigger(alarm(type="once", date="2026-11-17", time="07:30"), NOW), None)
check("разовый в прошлом: last", last_trigger(alarm(type="once", date="2026-11-17", time="07:30"), NOW),
      datetime(2026, 11, 17, 7, 30))
check("разовый сработавший не активен",
      next_trigger(alarm(type="once", date="2026-11-20", status="done"), NOW), None)
check("разовый отключён", next_trigger(alarm(type="once", date="2026-11-20", enabled=False), NOW), None)

# --- ежедневные ---
check("ежедневный: сегодня позже", next_trigger(alarm(time="12:00"), NOW), datetime(2026, 11, 18, 12, 0))
check("ежедневный: завтра", next_trigger(alarm(time="09:00"), NOW), datetime(2026, 11, 19, 9, 0))
check("ежедневный: граница минуты", next_trigger(alarm(time="10:00"), datetime(2026, 11, 18, 10, 0)),
      datetime(2026, 11, 19, 10, 0))
check("ежедневный: last сегодня",
      last_trigger(alarm(time="10:00"), datetime(2026, 11, 18, 10, 0)), datetime(2026, 11, 18, 10, 0))
check("ежедневный: last вчера",
      last_trigger(alarm(time="09:00"), datetime(2026, 11, 18, 8, 0)), datetime(2026, 11, 17, 9, 0))

# --- по дням недели ---
check("недельный: пн и пт, сейчас среда",
      next_trigger(alarm(type="weekly", days=[0, 4]), NOW), datetime(2026, 11, 20, 9, 0))
check("недельный: только среда, время прошло -> через неделю",
      next_trigger(alarm(type="weekly", days=[2]), NOW), datetime(2026, 11, 25, 9, 0))
check("недельный: только среда, время впереди",
      next_trigger(alarm(type="weekly", days=[2], time="12:00"), NOW), datetime(2026, 11, 18, 12, 0))
check("недельный: суббота и воскресенье",
      next_trigger(alarm(type="weekly", days=[5, 6]), NOW), datetime(2026, 11, 21, 9, 0))
check("недельный: все дни совпадают с ежедневным",
      next_trigger(alarm(type="weekly", days=list(range(7)), time="12:00"), NOW),
      datetime(2026, 11, 18, 12, 0))
check("недельный: без дней не срабатывает",
      next_trigger(alarm(type="weekly", days=[]), NOW), None)

# --- человекопонятные строки ---
h = lambda dt: humanize_next(dt, NOW)
check("минуты", h(datetime(2026, 11, 18, 10, 45)), "Через 45 мин")
check("сегодня", h(datetime(2026, 11, 18, 18, 30)), "Сегодня в 18:30")
check("завтра", h(datetime(2026, 11, 19, 7, 0)), "Завтра в 07:00")
check("день недели", h(datetime(2026, 11, 20, 9, 0)), "В пятницу в 09:00")
check("далёкая дата", h(datetime(2026, 12, 1, 9, 0)), "01.12.2026 в 09:00")
check("нет срабатываний", h(None), "—")
check("меньше минуты", h(datetime(2026, 11, 18, 10, 0, 1)), "Меньше минуты")

# --- дубликаты (могут сработать в одну минуту) ---
MON, TUE = "2026-11-23", "2026-11-24"  # понедельник и вторник
check("дубликат: два ежедневных в одно время",
      alarms_conflict(alarm(time="09:00"), alarm(time="09:00")), True)
check("не дубликат: разное время",
      alarms_conflict(alarm(time="09:00"), alarm(time="09:30")), False)
check("дубликат: недельные с пересечением дней",
      alarms_conflict(alarm(type="weekly", days=[0, 1]), alarm(type="weekly", days=[1, 2])), True)
check("не дубликат: недельные без пересечения",
      alarms_conflict(alarm(type="weekly", days=[0]), alarm(type="weekly", days=[3])), False)
check("дубликат: разовый в пн + недельный с пн",
      alarms_conflict(alarm(type="once", date=MON), alarm(type="weekly", days=[0])), True)
check("не дубликат: разовый во вт + недельный с пн",
      alarms_conflict(alarm(type="once", date=TUE), alarm(type="weekly", days=[0])), False)
check("дубликат: разовый + ежедневный",
      alarms_conflict(alarm(type="once", date=MON), alarm(type="daily")), True)
check("не дубликат: разовые на разные даты",
      alarms_conflict(alarm(type="once", date=MON), alarm(type="once", date=TUE)), False)
check("не дубликат: один отключён",
      alarms_conflict(alarm(time="09:00", enabled=False), alarm(time="09:00")), False)

# --- восстановление записи без названия ---
previous_language = language()
try:
    for code, expected in (("ru", "Будильник"), ("en", "Alarm")):
        set_language(code)
        restored = Alarm.from_dict({"type": "daily", "time": "09:00"})
        assert restored.name, "отсутствующее имя должно получить локализованное значение"
        check(f"имя без name ({code})", restored.name, expected)
        assert restored.name == t("alarm.default_name")
        assert restored.id, "должен быть создан идентификатор будильника"
    set_language("en")
    check("английский день недели", h(datetime(2026, 11, 20, 9, 0)), "On Friday at 09:00")
finally:
    set_language(previous_language)

print("\nВсе проверки планировщика пройдены.")
