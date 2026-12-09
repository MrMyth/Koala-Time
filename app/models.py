"""Модель будильника."""
import uuid
from dataclasses import dataclass, field, asdict

from .i18n import t

WEEKDAY_SHORT = [f"weekday.short.{i}" for i in range(7)]
ALARM_TYPES = {"once": "alarm.type.once", "daily": "alarm.type.daily", "weekly": "alarm.type.weekly"}


@dataclass
class Alarm:
    id: str = ""
    name: str = ""
    type: str = "daily"          # once | daily | weekly
    time: str = "08:00"          # "ЧЧ:ММ"
    date: str = ""               # "ГГГГ-ММ-ДД" (для разового)
    days: list = field(default_factory=list)  # номера дней недели 0=Пн .. 6=Вс (для недельного)
    sound: str = "koala_default.wav"
    volume: int = 70             # 1..100
    enabled: bool = True
    silent: bool = False         # этот будильник без звука (окно появляется без сигнала)
    notify_only: bool = False    # без окна будильника: только системное уведомление
    status: str = "active"       # active | done | missed (важно только для разовых)
    last_fired: str = ""         # ISO-время последнего обработанного срабатывания

    def __post_init__(self):
        if not self.id:
            self.id = uuid.uuid4().hex

    # ---------- сериализация ----------

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict) -> "Alarm":
        if not isinstance(raw, dict):
            raise ValueError(t("alarm.error.not_dict"))
        alarm = cls()
        alarm.id = str(raw.get("id") or uuid.uuid4().hex)
        alarm.name = (str(raw.get("name") or t("alarm.default_name")))[:100]
        alarm_type = str(raw.get("type") or "daily")
        alarm.type = alarm_type if alarm_type in ALARM_TYPES else "daily"
        alarm.time = _valid_time(str(raw.get("time") or "08:00"))
        alarm.date = str(raw.get("date") or "")
        days = raw.get("days") or []
        if isinstance(days, list):
            alarm.days = sorted({d for d in days if type(d) is int and 0 <= d <= 6})
        sound = str(raw.get("sound") or "")
        alarm.sound = sound
        volume_raw = raw.get("volume", 70)
        if isinstance(volume_raw, bool):
            raise ValueError(t("alarm.error.bad_volume", value=volume_raw))
        if isinstance(volume_raw, float) and not volume_raw.is_integer():
            raise ValueError(t("alarm.error.bad_volume", value=volume_raw))
        try:
            volume = int(volume_raw)
        except (TypeError, ValueError, OverflowError) as e:
            raise ValueError(t("alarm.error.bad_volume", value=volume_raw)) from e
        alarm.volume = max(1, min(100, volume))
        alarm.enabled = bool(raw.get("enabled", True))
        alarm.silent = bool(raw.get("silent", False))
        alarm.notify_only = bool(raw.get("notify_only", False))
        st = str(raw.get("status") or "active")
        alarm.status = st if st in ("active", "done", "missed") else "active"
        alarm.last_fired = str(raw.get("last_fired") or "")
        return alarm

    # ---------- отображение ----------

    def type_title(self) -> str:
        key = ALARM_TYPES.get(self.type)
        return t(key) if key else self.type

    def days_title(self) -> str:
        if self.type == "daily":
            return t("alarm.days.every")
        if self.type == "once":
            return self.date
        if not self.days:
            return t("alarm.days.empty")
        return t("names.separator").join(t(WEEKDAY_SHORT[d]) for d in self.days)


def _valid_time(value: str) -> str:
    try:
        h, m = value.split(":")
        h, m = int(h), int(m)
        if 0 <= h < 24 and 0 <= m < 60:
            return f"{h:02d}:{m:02d}"
    except (ValueError, TypeError):
        pass
    return "08:00"
