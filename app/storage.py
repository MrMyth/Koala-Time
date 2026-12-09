"""Хранение данных в JSON: безопасная запись, резервные копии, восстановление после сбоя."""
import glob
import json
import os
import shutil
import time

from .i18n import languages, t
from .logger import get_logger
from .models import Alarm

log = get_logger()

SCHEMA_VERSION = 1

DEFAULT_CONFIG = {
    "version": SCHEMA_VERSION,
    "language": "ru",           # язык интерфейса: ru | en
    "silent_mode": False,          # тихий режим: без звука, но будильники срабатывают
    "close_action": "tray",        # tray — сворачивать в трей, exit — завершать приложение
    "missed_policy": "skip",       # skip — пропускать пропущенные, fire — срабатывать после запуска/пробуждения
    "missed_grace_minutes": 15,    # интервал, в течение которого пропущенный будильник ещё срабатывает
    "autostart": False,            # автозапуск с Windows
    "start_to_tray": False,        # сворачивать в трей сразу после запуска
}


class JsonStore:
    """Атомарная запись JSON через временный файл + резервная копия .bak."""

    def __init__(self, path: str, parse=None):
        self.path = path
        self._parse = parse

    def _read(self, p: str):
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)

    def _validated(self, p: str):
        data = self._read(p)
        return self._parse(data) if self._parse is not None else data

    def load(self, default_factory):
        """Возвращает (данные, статус): ok | bak | corrupt | new.

        Резервная копия используется не только при битом основном файле, но и
        когда основной файл отсутствует или не проходит проверку схемы.
        """
        had_main = os.path.isfile(self.path)
        had_backup = os.path.isfile(self.path + ".bak")
        if had_main:
            try:
                return self._validated(self.path), "ok"
            except OSError as e:
                # Недоступный файл нельзя считать повреждённым: его нельзя
                # ни quarantine-ить, ни заменять резервной копией.
                log.error(t("log.file_read_error"), self.path, e)
                raise
            except (json.JSONDecodeError, UnicodeError, ValueError, TypeError, OverflowError) as e:
                log.error(t("log.file_corrupt"), self.path, e)
                self._quarantine(self.path)
        elif os.path.isfile(self.path + ".bak"):
            log.warning(t("log.main_missing"), self.path)

        if os.path.isfile(self.path + ".bak"):
            try:
                return self._validated(self.path + ".bak"), "bak"
            except OSError as e:
                log.error(t("log.file_read_error"), self.path + ".bak", e)
                raise
            except (json.JSONDecodeError, UnicodeError, ValueError, TypeError, OverflowError) as e:
                log.error(t("log.bak_corrupt"), self.path + ".bak", e)
                self._quarantine(self.path + ".bak")
        return default_factory(), "corrupt" if had_main or had_backup else "new"

    def save(self, data: dict) -> None:
        if self._parse is not None:
            validated = self._parse(data)
            if isinstance(data, dict) and isinstance(validated, dict):
                data = validated
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            # Повреждённый основной файл не должен заменить хорошую копию.
            if os.path.isfile(self.path):
                try:
                    self._validated(self.path)
                except OSError:
                    raise
                except (json.JSONDecodeError, UnicodeError, ValueError, TypeError, OverflowError):
                    pass
                else:
                    backup_tmp = self.path + ".bak.tmp"
                    try:
                        shutil.copy2(self.path, backup_tmp)
                        os.replace(backup_tmp, self.path + ".bak")
                    except Exception:
                        try:
                            os.remove(backup_tmp)
                        except OSError:
                            pass
                        raise
            os.replace(tmp, self.path)
        except Exception as e:
            log.error(t("log.write_error"), self.path, e)
            if os.path.isfile(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass
            raise

    def _quarantine(self, p: str) -> None:
        """Повреждённый файл переименовывается, а не удаляется — данные не теряются."""
        stamp = int(time.time())
        base = f"{p}.corrupt-{stamp}"
        candidate = base
        suffix = 1
        reserved = None
        while reserved is None:
            try:
                reserved = os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                candidate = f"{base}-{suffix}"
                suffix += 1
            except OSError:
                return
        os.close(reserved)
        try:
            os.replace(p, candidate)
        except OSError:
            try:
                os.remove(candidate)
            except OSError:
                pass


class ConfigStore:
    def __init__(self, path: str):
        self._store = JsonStore(path, parse=self._parse)
        self._data = dict(DEFAULT_CONFIG)
        self.last_recovery = None
        self.load()

    @staticmethod
    def _parse(raw):
        if not isinstance(raw, dict):
            raise ValueError(t("log.config_bad_structure"))
        data = dict(DEFAULT_CONFIG)
        data.update({k: v for k, v in raw.items() if k in DEFAULT_CONFIG})
        return {k: ConfigStore._normalize(k, v) for k, v in data.items()}

    @staticmethod
    def _normalize(key: str, value):
        """Приводит известные настройки к ожидаемому типу и диапазону."""
        if key not in DEFAULT_CONFIG:
            raise ValueError(t("log.config_bad_structure"))
        if key == "version":
            if type(value) is not int or value != SCHEMA_VERSION:
                raise ValueError(t("log.config_bad_structure"))
            return value
        try:
            if key == "language":
                return value if value in languages() else DEFAULT_CONFIG["language"]
            if key in ("silent_mode", "autostart", "start_to_tray"):
                if isinstance(value, bool):
                    return value
                if isinstance(value, int) and value in (0, 1):
                    return bool(value)
                if isinstance(value, str):
                    normalized = value.strip().lower()
                    if normalized in ("1", "true", "yes", "on"):
                        return True
                    if normalized in ("", "0", "false", "no", "off"):
                        return False
                    return DEFAULT_CONFIG[key]
                return DEFAULT_CONFIG[key]
            if key == "close_action":
                return value if value in ("tray", "exit") else DEFAULT_CONFIG["close_action"]
            if key == "missed_policy":
                return value if value in ("skip", "fire") else DEFAULT_CONFIG["missed_policy"]
            if key == "missed_grace_minutes":
                if isinstance(value, bool):
                    raise ValueError
                if isinstance(value, float) and (not value.is_integer()):
                    raise ValueError
                value_int = int(value)
                return max(1, min(720, value_int))
        except (TypeError, ValueError, OverflowError):
            return DEFAULT_CONFIG[key]
        return value

    def load(self) -> None:
        raw, status = self._store.load(lambda: dict(DEFAULT_CONFIG))
        self.last_recovery = status if status in ("bak", "corrupt") else None
        if isinstance(raw, dict):
            self._data = dict(DEFAULT_CONFIG)
            self._data.update({k: v for k, v in raw.items() if k in DEFAULT_CONFIG})
        self._data = {k: self._normalize(k, v) for k, v in self._data.items()}
        if not os.path.isfile(self._store.path):
            self._store.save(self._data)  # создаём файл настроек при первом запуске

    def get(self, key: str, default=None):
        return self._data.get(key, DEFAULT_CONFIG.get(key, default))

    def set(self, key: str, value) -> None:
        if key not in DEFAULT_CONFIG:
            raise ValueError(t("log.config_bad_structure"))
        candidate = dict(self._data)
        candidate[key] = self._normalize(key, value)
        self._store.save(candidate)
        self._data = candidate

    def set_many(self, values: dict) -> None:
        """Пакетная запись: одна перезапись JSON вместо серии мелких."""
        unknown = set(values) - set(DEFAULT_CONFIG)
        if unknown:
            raise ValueError(t("log.config_bad_structure"))
        candidate = dict(self._data)
        for key, value in values.items():
            candidate[key] = self._normalize(key, value)
        self._store.save(candidate)
        self._data = candidate

    def as_dict(self) -> dict:
        return dict(self._data)

    def replace_from(self, raw: dict) -> None:
        """Импорт настроек: принимаются только известные ключи."""
        candidate = dict(self._data)
        for k in DEFAULT_CONFIG:
            if k in raw:
                candidate[k] = self._normalize(k, raw[k])
        self._store.save(candidate)
        self._data = candidate

    def reset_defaults(self) -> None:
        candidate = dict(DEFAULT_CONFIG)
        self._store.save(candidate)
        self._data = candidate


def parse_alarms(raw) -> list:
    if not isinstance(raw, dict) or not isinstance(raw.get("alarms"), list):
        raise ValueError(t("log.alarms_bad_structure"))
    version = raw.get("version", SCHEMA_VERSION)
    if type(version) is not int or version != SCHEMA_VERSION:
        raise ValueError(t("log.alarms_bad_structure"))
    alarms = []
    seen_ids = set()
    for index, item in enumerate(raw["alarms"], start=1):
        try:
            alarm = Alarm.from_dict(item)
        except Exception as e:
            raise ValueError(f"{index}: {e}") from e
        if alarm.id in seen_ids:
            raise ValueError(t("alarm.error.duplicate_id", alarm_id=alarm.id))
        seen_ids.add(alarm.id)
        alarms.append(alarm)
    return alarms


class AlarmsStore:
    def __init__(self, path: str, backups_dir: str):
        self._store = JsonStore(path, parse=parse_alarms)
        self._backups_dir = backups_dir
        self.alarms: list = []
        self.last_recovery = None  # None | "bak" | "empty"

    def load(self) -> None:
        self.last_recovery = None
        alarms, status = self._store.load(lambda: [])
        self.alarms = alarms

        if status == "bak":
            self.last_recovery = "bak"
            log.warning(t("log.alarms_restored"))
        elif status == "corrupt":
            self.last_recovery = "empty"
            log.warning(t("log.restore_failed"))

        if status == "new":
            self.save()  # создаём файл будильников при первом запуске

    def save(self) -> None:
        self._safety_backup_before_empty()
        self._store.save({"version": SCHEMA_VERSION, "alarms": [a.to_dict() for a in self.alarms]})

    def _commit(self, alarms: list, backup: bool = False) -> None:
        if backup:
            self.backup()
        elif not alarms:
            self._safety_backup_before_empty()
        self._store.save({"version": SCHEMA_VERSION, "alarms": [a.to_dict() for a in alarms]})
        self.alarms = alarms

    def _safety_backup_before_empty(self) -> None:
        """Страховка (ТЗ 3.3.6): перед записью пустого списка, когда в файле ещё есть
        будильники, автоматически сохраняем копию — список не может «незаметно» опустеть."""
        if self.alarms or not os.path.isfile(self._store.path):
            return
        try:
            with open(self._store.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if not isinstance(raw, dict):
                return
            items = raw.get("alarms")
            if not isinstance(items, list) or not items:
                return
            log.warning(t("log.safety_copy"), len(items))
            self.backup()
        except Exception as e:
            log.warning(t("log.pre_save_check_failed"), e)

    def get(self, alarm_id: str):
        for a in self.alarms:
            if a.id == alarm_id:
                return a
        return None

    def add(self, alarm: Alarm) -> None:
        if any(a.id == alarm.id for a in self.alarms):
            raise ValueError(t("alarm.error.duplicate_id", alarm_id=alarm.id))
        self._commit([*self.alarms, alarm])

    def update(self, alarm: Alarm) -> None:
        if sum(a.id == alarm.id for a in self.alarms) != 1:
            raise ValueError(t("alarm.error.not_found", alarm_id=alarm.id))
        self._commit([alarm if a.id == alarm.id else a for a in self.alarms])

    def remove(self, alarm_id: str) -> None:
        self._commit([a for a in self.alarms if a.id != alarm_id])

    def replace_all(self, alarms: list) -> None:
        self._commit(list(alarms), backup=True)

    def backup(self) -> str:
        """Резервная копия файла будильников с отметкой времени. Хранятся последние 20."""
        if not os.path.isfile(self._store.path):
            return ""
        os.makedirs(self._backups_dir, exist_ok=True)
        stamp = time.strftime("%Y%m%d_%H%M%S")
        dst = os.path.join(self._backups_dir, f"alarms_backup_{stamp}.json")
        try:
            shutil.copy2(self._store.path, dst)
            old = sorted(glob.glob(os.path.join(self._backups_dir, "alarms_backup_*.json")))
            for p in old[:-20]:
                os.remove(p)
            log.info(t("log.backup_created"), dst)
            return dst
        except OSError as e:
            log.error(t("log.backup_failed"), e)
            return ""

