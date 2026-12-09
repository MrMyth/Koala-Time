"""Проверка сервисных операций в настройках и оптимизации автозапуска.

Запуск: venv/Scripts/python.exe tests/test_settings_rollback.py
Тест работает в изолированном хранилище: реальные данные, папка автозапуска
и реестр Windows не затрагиваются.
"""
import atexit
import json
import os
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_test_home = tempfile.TemporaryDirectory(prefix="koala_test_settings_")
atexit.register(_test_home.cleanup)
os.environ["KOALA_HOME"] = _test_home.name

from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication

app = QApplication([])
app.setQuitOnLastWindowClosed(False)

from app import paths, system
from app.engine import AlarmEngine
from app.i18n import set_language, t
from app.models import Alarm
from app.sound import SoundEngine
from app.storage import AlarmsStore, ConfigStore
from app.ui import settings_dialog as settings_ui
from app.ui.main_window import MainWindow
from app.ui.settings_dialog import SettingsDialog

paths.ensure_dirs()

# подменяем «внешний мир»: папку автозапуска и создание .lnk
os.makedirs(os.path.join(os.environ["KOALA_HOME"], "startup"), exist_ok=True)
system.startup_dir = lambda: os.path.join(os.environ["KOALA_HOME"], "startup")
shortcut_calls = []


def fake_create_shortcut(lnk_path, *args, **kwargs):
    shortcut_calls.append(1)
    with open(lnk_path, "wb") as f:  # метка существования ярлыка
        f.write(b"fake")
    return True


system.create_shortcut = fake_create_shortcut
remove_calls = []


def fake_remove_shortcut(lnk_path):
    remove_calls.append(lnk_path)
    try:
        os.remove(lnk_path)
    except FileNotFoundError:
        pass
    except OSError:
        return False
    return True


system.remove_shortcut = fake_remove_shortcut

cfg = ConfigStore(paths.settings_json())
alarms = AlarmsStore(paths.alarms_json(), paths.backups_dir())
alarms.load()
alarms.replace_all([Alarm(type="daily", name="Original", time="08:00", sound="",
                          volume=70, enabled=True, silent=False, notify_only=False)])
cfg.set("language", "en")
cfg.set("silent_mode", True)
set_language("en")

win = MainWindow(alarms, cfg, AlarmEngine(alarms, cfg), SoundEngine())


def confirm_all(*args):
    return True


# сброс и «Отмена» — изменения должны откатиться
dlg = SettingsDialog(cfg, alarms, win)
dlg._confirm = confirm_all
dlg._reset_all()
assert alarms.alarms == [], "сброс должен очистить список"
assert cfg.get("silent_mode") is False, "сброс должен сбросить настройки"
dlg.reject()
assert len(alarms.alarms) == 1 and alarms.alarms[0].name == "Original", \
    "будильники должны восстановиться при отмене"
assert cfg.get("silent_mode") is True, "настройки должны восстановиться при отмене"
print("ok: сброс -> Отмена откатывает будильники и настройки")

# сброс и «Сохранить» — изменения остаются
dlg = SettingsDialog(cfg, alarms, win)
dlg._confirm = confirm_all
dlg._reset_alarms()
assert alarms.alarms == []
dlg._apply()
assert alarms.alarms == [], "подтверждение должно оставить сброс"
print("ok: сброс -> Сохранить оставляет изменение")

# ярлык создаётся один раз и пересоздаётся только при изменении параметров
shortcut_calls.clear()
assert system.ensure_autostart(True) is True, "создание автозапуска должно вернуть True"
assert len(shortcut_calls) == 1, "ярлык должен создаться один раз"
assert system.ensure_autostart(True) is True, "существующий корректный ярлык считаем успехом"
assert len(shortcut_calls) == 1, "повторный запуск не должен пересоздавать ярлык"
print("ok: ярлык автозапуска не пересоздаётся при каждом запуске")

meta = system._autostart_meta_path()
with open(meta, "r", encoding="utf-8") as f:
    saved = json.load(f)
saved["target"] = "C:\\moved\\pythonw.exe"
with open(meta, "w", encoding="utf-8") as f:
    json.dump(saved, f)
assert system.ensure_autostart(True) is True, "починка автозапуска должна вернуть True"
assert len(shortcut_calls) == 2, "ярлык должен починиться после переноса приложения"
print("ok: ярлык восстанавливается при изменении пути приложения")

assert system.ensure_autostart(False) is True, "успешное удаление автозапуска должно вернуть True"
assert remove_calls, "удаление автозапуска не вызвано"
with patch.object(system, "remove_shortcut", return_value=False):
    assert system.ensure_autostart(False) is False, "ошибка удаления должна возвращать False"

# Неудачное создание ярлыка не должно подтверждать autostart=True в настройках.
dlg = SettingsDialog(cfg, alarms, win, parent=win)
dlg.autostart_check.setChecked(True)
with patch.object(system, "ensure_autostart", return_value=False) as ensure, \
        patch.object(settings_ui.QMessageBox, "information"), \
        patch.object(settings_ui.QMessageBox, "warning"), \
        patch.object(settings_ui.QMessageBox, "critical"):
    dlg._apply()
ensure.assert_any_call(True)
assert cfg.get("autostart") is False, "ошибка автозапуска подтверждена как True"
print("ok: ошибка создания автозапуска не подтверждает настройку")

# Сброс настроек должен сообщить о неудачной синхронизации ярлыка.
dlg = SettingsDialog(cfg, alarms, win, parent=win)
dlg._confirm = confirm_all
with patch.object(system, "ensure_autostart", return_value=False), \
        patch.object(settings_ui.QMessageBox, "warning") as warning:
    dlg._reset_settings()
assert cfg.get("autostart") is False
assert any(call.args[2] == t("settings.autostart.sync_fail") for call in warning.call_args_list)
dlg.close()
app.processEvents()
print("ok: сброс настроек сообщает об ошибке синхронизации автозапуска")

# Откат тоже не должен молча расходиться с фактическим ярлыком.
cfg.set("autostart", True)
dlg = SettingsDialog(cfg, alarms, win, parent=win)
dlg._snapshot_settings()
cfg.set("autostart", False)
dlg.show()
app.processEvents()
with patch.object(system, "ensure_autostart", return_value=False), \
        patch.object(settings_ui.QMessageBox, "warning") as warning:
    dlg.reject()
assert dlg.isVisible(), "ошибка автозапуска не должна закрывать диалог отката"
assert len(dlg._undo_stack) == 1
assert any(call.args[2] == t("settings.autostart.sync_fail") for call in warning.call_args_list)
with patch.object(system, "ensure_autostart", return_value=True), \
        patch.object(settings_ui.QMessageBox, "warning"):
    dlg.reject()
assert not dlg.isVisible()
assert dlg._undo_stack == []
dlg.deleteLater()
print("ok: откат автозапуска сообщает об ошибке и сохраняет повторную попытку")

cfg.set("silent_mode", True)
with patch.object(cfg._store, "save", side_effect=OSError("disk full")), \
        patch.object(settings_ui.QMessageBox, "warning"), \
        patch.object(win._sound, "stop_all") as stop_all:
    win.set_silent(False)
assert cfg.get("silent_mode") is True, "ошибка записи изменила настройку в памяти"
assert win.silent_btn.isChecked() is True, "кнопка не вернулась к сохранённому состоянию"
stop_all.assert_called_once_with()
print("ok: ошибка сохранения тихого режима откатывает UI и останавливает звук")

# Импорт настроек не должен принимать экспорт будильников и сообщать об успехе.
import_path = os.path.join(os.environ["KOALA_HOME"], "wrong_settings.json")
with open(import_path, "w", encoding="utf-8") as f:
    json.dump({"version": 1, "alarms": []}, f)
dlg = SettingsDialog(cfg, alarms, win, parent=win)
with patch.object(settings_ui.QFileDialog, "getOpenFileName", return_value=(import_path, "")), \
        patch.object(settings_ui.QMessageBox, "warning") as warning, \
        patch.object(settings_ui.QMessageBox, "information") as information:
    dlg._import_settings()
warning.assert_called_once()
information.assert_not_called()
assert dlg._undo_stack == []
dlg.deleteLater()
print("ok: импорт настроек отклоняет чужую JSON-схему")

# Сбой синхронизации автозапуска не должен требовать второй записи настроек.
import_path = os.path.join(os.environ["KOALA_HOME"], "settings.json")
with open(import_path, "w", encoding="utf-8") as f:
    json.dump({"language": "ru", "autostart": True}, f)
dlg = SettingsDialog(cfg, alarms, win, parent=win)
language_before = cfg.get("language")
with patch.object(settings_ui.QFileDialog, "getOpenFileName", return_value=(import_path, "")), \
        patch.object(system, "ensure_autostart", return_value=False), \
        patch.object(cfg, "set", side_effect=OSError("second write failed")) as second_write, \
        patch.object(settings_ui.QMessageBox, "warning"), \
        patch.object(settings_ui.QMessageBox, "information"):
    dlg._import_settings()
second_write.assert_not_called()
assert cfg.get("language") == "ru"
assert cfg.get("autostart") is False
assert len(dlg._undo_stack) == 1
dlg.reject()
assert cfg.get("language") == language_before
dlg.deleteLater()
print("ok: импорт настроек применяется одной транзакцией")

# Неудачный откат остаётся доступным для повторной попытки и не закрывает диалог.
dlg = SettingsDialog(cfg, alarms, win, parent=win)
dlg._snapshot_settings()
cfg.set("silent_mode", False)
dlg.show()
app.processEvents()
with patch.object(cfg, "replace_from", side_effect=OSError("rollback denied")), \
        patch.object(settings_ui.QMessageBox, "warning") as warning:
    dlg.reject()
assert dlg.isVisible(), "неудачный откат не должен закрывать диалог"
assert len(dlg._undo_stack) == 1
assert any(call.args[2] == t("settings.rollback_fail.body") for call in warning.call_args_list)
dlg.reject()
assert cfg.get("silent_mode") is True
assert dlg._undo_stack == []
dlg.deleteLater()
print("ok: ошибка отката видима и отмена повторяется")

# Неудачный полный сброс не должен стирать более ранний undo-снимок.
cfg_before = cfg.as_dict()
dlg = SettingsDialog(cfg, alarms, win, parent=win)
dlg._confirm = confirm_all
dlg._reset_settings()
assert len(dlg._undo_stack) == 1
with patch.object(alarms, "replace_all", side_effect=OSError("alarm write denied")), \
        patch.object(settings_ui.QMessageBox, "warning"):
    dlg._reset_all()
assert len(dlg._undo_stack) == 1
dlg.reject()
assert cfg.as_dict() == cfg_before
dlg.deleteLater()
print("ok: неудачный полный сброс сохраняет предыдущий откат")

# Ошибка JSON после изменения ярлыка требует явного предупреждения о расхождении.
dlg = SettingsDialog(cfg, alarms, win, parent=win)
dlg.autostart_check.setChecked(True)
with patch.object(cfg._store, "save", side_effect=OSError("disk full")), \
        patch.object(system, "ensure_autostart", side_effect=[True, False]), \
        patch.object(settings_ui.QMessageBox, "warning") as warning:
    dlg._apply()
messages = [call.args[2] for call in warning.call_args_list]
assert t("settings.save_fail.body") in messages
assert t("settings.autostart.sync_fail") in messages
dlg.deleteLater()
print("ok: сбой сохранения сообщает об ошибке отката автозапуска")

for child in win.findChildren(SettingsDialog):
    child.close()
    child.deleteLater()
QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
win.close()
app.processEvents()
app.shutdown()
print("SETTINGS OK: сервисные операции и автозапуск работают корректно")
