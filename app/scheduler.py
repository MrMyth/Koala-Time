"""Чистая логика расписания (без Qt) — расчёт срабатываний и человекопонятных строк."""
from datetime import datetime, timedelta, date, time as dtime

from .i18n import t
from .models import Alarm

# Ключи локализации для строки «в понедельник», «во вторник» ...
WEEKDAY_ACCUSATIVE = [f"weekday.acc.{i}" for i in range(7)]


def parse_hhmm(value: str):
    try:
        h, m = value.split(":")
        h, m = int(h), int(m)
        if 0 <= h < 24 and 0 <= m < 60:
            return h, m
    except (ValueError, TypeError):
        pass
    return None


def at_time(day: date, hhmm: str) -> datetime:
    parsed = parse_hhmm(hhmm)
    if parsed is None:
        raise ValueError(t("alarm.error.bad_time", value=hhmm))
    h, m = parsed
    return datetime.combine(day, dtime(h, m))


def _target_days(alarm: Alarm) -> set:
    if alarm.type == "daily":
        return set(range(7))
    return {int(d) for d in (alarm.days or []) if 0 <= int(d) <= 6}


def next_trigger(alarm: Alarm, now: datetime):
    """Ближайшее будущее срабатывание (строго позже now) или None."""
    if not alarm.enabled or parse_hhmm(alarm.time) is None:
        return None
    if alarm.type == "once":
        if alarm.status != "active" or not alarm.date:
            return None
        try:
            dt = at_time(date.fromisoformat(alarm.date), alarm.time)
        except ValueError:
            return None
        return dt if dt > now else None
    days = _target_days(alarm)
    for i in range(8):
        d = now.date() + timedelta(days=i)
        if d.weekday() in days:
            dt = at_time(d, alarm.time)
            if dt > now:
                return dt
    return None


def last_trigger(alarm: Alarm, now: datetime):
    """Последнее срабатывание <= now (для разового — его единственное время, если уже прошло)."""
    if parse_hhmm(alarm.time) is None:
        return None
    if alarm.type == "once":
        if not alarm.date:
            return None
        try:
            dt = at_time(date.fromisoformat(alarm.date), alarm.time)
        except ValueError:
            return None
        return dt if dt <= now else None
    days = _target_days(alarm)
    for i in range(8):
        d = now.date() - timedelta(days=i)  # от сегодня к прошлому
        if d.weekday() in days:
            dt = at_time(d, alarm.time)
            if dt <= now:
                return dt
    return None


def humanize_next(dt, now: datetime) -> str:
    """«Через 15 минут», «Сегодня в 18:30», «Завтра в 07:00», «в четверг в 09:00» ..."""
    if dt is None:
        return t("common.none")
    delta = dt - now
    if delta <= timedelta(0):
        return t("humanize.now")
    minutes = int(delta.total_seconds() // 60)
    if minutes < 1:
        return t("humanize.less_minute")
    if minutes < 60:
        return t("humanize.minutes", minutes=minutes)
    hm = dt.strftime("%H:%M")
    if dt.date() == now.date():
        return t("humanize.today", time=hm)
    if dt.date() == now.date() + timedelta(days=1):
        return t("humanize.tomorrow", time=hm)
    if delta < timedelta(days=7):
        day = t(WEEKDAY_ACCUSATIVE[dt.weekday()])
        day = day[:1].upper() + day[1:]
        return t("humanize.weekday", day=day, time=hm)
    date_value = t("date.short",
                   day=f"{dt.day:02d}", month=f"{dt.month:02d}", year=dt.year)
    return t("humanize.date", date=date_value, time=hm)


def fires_on(alarm: Alarm, d: date) -> bool:
    """Срабатывает ли будильник в указанный день (без учёта времени)."""
    if not alarm.enabled:
        return False
    if alarm.type == "once":
        return bool(alarm.date) and alarm.date == d.isoformat()
    if alarm.type == "daily":
        return True
    return d.weekday() in _target_days(alarm)


def alarms_conflict(a: Alarm, b: Alarm) -> bool:
    """Могут ли два будильника сработать в одну и ту же минуту."""
    if a.time != b.time or not (a.enabled and b.enabled):
        return False
    if a.type == "once" and a.status != "active":
        return False
    if b.type == "once" and b.status != "active":
        return False
    if a.type == "once" and b.type == "once":
        return bool(a.date) and a.date == b.date
    for once, other in ((a, b), (b, a)):
        if once.type == "once":
            try:
                return fires_on(other, date.fromisoformat(once.date))
            except ValueError:
                return False
    # оба повторяющиеся: пересечение дней
    days_a = set(range(7)) if a.type == "daily" else _target_days(a)
    days_b = set(range(7)) if b.type == "daily" else _target_days(b)
    return bool(days_a & days_b)
