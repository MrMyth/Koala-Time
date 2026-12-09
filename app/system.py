"""Интеграция с Windows: ярлыки (автозапуск, рабочий стол), открытие папок."""
import ctypes
import os
import subprocess
import sys

from . import paths
from .i18n import t
from .logger import get_logger

log = get_logger()

STARTUP_LNK_NAME = "Koala Time.lnk"
FROZEN_STARTUP_LNK_NAME = "Koala Time (EXE).lnk"

# Технический идентификатор и «красивое» имя приложения для Windows
APP_USER_MODEL_ID = "Koala.Time.App"
APP_DISPLAY_NAME = "Koala Time"


def register_app_identity(display_name: str = APP_DISPLAY_NAME, icon_path: str = "") -> bool:
    """Регистрирует отображаемое имя и значок для AppUserModelID (HKCU, без прав администратора).

    Благодаря этому системные уведомления показывают «Koala Time» вместо технического
    «Koala.Time.App». Это не хранение настроек (они живут в JSON) — только интеграция
    с Windows, как ярлык автозапуска; запись обновляется при каждом запуске.
    """
    import winreg

    if not icon_path:
        icon_path = paths.icon_ico()
    key_path = rf"SOFTWARE\Classes\AppUserModelId\{APP_USER_MODEL_ID}"
    try:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, display_name)
            if os.path.isfile(icon_path):
                winreg.SetValueEx(k, "IconUri", 0, winreg.REG_SZ, icon_path)
        log.info(t("log.identity_registered"), APP_USER_MODEL_ID, display_name)
        return True
    except OSError as e:
        log.warning(t("log.identity_failed"), e)
        return False


def _ps_quote(s: str) -> str:
    return s.replace("'", "''")


def create_shortcut(lnk_path: str, target: str, args: str, workdir: str,
                    icon: str = "", description: str = "") -> bool:
    """Создание .lnk через PowerShell (COM WScript.Shell) — без дополнительных библиотек."""
    parts = [
        "$ws = New-Object -ComObject WScript.Shell",
        f"$sc = $ws.CreateShortcut('{_ps_quote(lnk_path)}')",
        f"$sc.TargetPath = '{_ps_quote(target)}'",
        f"$sc.Arguments = '{_ps_quote(args)}'",
        f"$sc.WorkingDirectory = '{_ps_quote(workdir)}'",
    ]
    if icon:
        parts.append(f"$sc.IconLocation = '{_ps_quote(icon)}'")
    if description:
        parts.append(f"$sc.Description = '{_ps_quote(description)}'")
    parts.append("$sc.Save()")
    script = "; ".join(parts)
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=True, timeout=30, capture_output=True, text=True,
        )
        log.info(t("log.shortcut_created"), lnk_path)
        return True
    except subprocess.CalledProcessError as e:
        detail = (e.stderr or e.stdout or "").strip()
        log.error(t("log.shortcut_failed"), lnk_path, e,
                  f" | PowerShell: {detail}" if detail else "")
        return False
    except Exception as e:
        log.error(t("log.shortcut_failed_alt"), lnk_path, e)
        return False


def remove_shortcut(lnk_path: str) -> bool:
    try:
        if os.path.isfile(lnk_path):
            os.remove(lnk_path)
            log.info(t("log.shortcut_removed"), lnk_path)
        return True
    except OSError as e:
        log.error(t("log.shortcut_remove_failed"), lnk_path, e)
        return False


def _launch_params():
    """(target, arguments, workdir) для запуска Koala Time из ярлыка."""
    if getattr(sys, "frozen", False):
        return sys.executable, "", paths.base_dir()
    pythonw = os.path.join(paths.base_dir(), "venv", "Scripts", "pythonw.exe")
    if os.path.isfile(pythonw):
        return pythonw, f'"{paths.main_py()}"', paths.base_dir()
    # запасной вариант: системный Python (будет видно консольное окно)
    return sys.executable, f'"{paths.main_py()}"', paths.base_dir()


def startup_dir() -> str:
    return os.path.join(os.environ.get("APPDATA", ""),
                        "Microsoft", "Windows", "Start Menu", "Programs", "Startup")


def _startup_lnk_name() -> str:
    """Раздельные имена ярлыков автозапуска исходной и EXE-версий."""
    return FROZEN_STARTUP_LNK_NAME if getattr(sys, "frozen", False) else STARTUP_LNK_NAME


def _autostart_shortcut_path() -> str:
    return os.path.join(startup_dir(), _startup_lnk_name())


def desktop_dir() -> str:
    """Настоящая папка рабочего стола (учитывает перенос профиля и OneDrive)."""
    try:
        CSIDL_DESKTOPDIRECTORY = 0x0010
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_DESKTOPDIRECTORY, None, 0, buf) == 0 and buf.value:
            return buf.value
    except Exception as e:
        log.warning(t("log.desktop_dir_failed"), e)
    return os.path.join(os.environ.get("USERPROFILE", os.path.expanduser("~")), "Desktop")


def _autostart_meta_path() -> str:
    """Признак параметров последнего ярлыка — лежит вместе с настройками приложения."""
    return os.path.join(paths.settings_dir(), "autostart.lnk.meta")


def _autostart_params() -> dict:
    target, args, workdir = _launch_params()
    return {
        "target": target,
        "args": args,
        "workdir": workdir,
        "icon": paths.icon_ico(),
        "description": t("shortcut.autostart.description"),
    }


def ensure_autostart(enabled: bool) -> bool:
    """Включает/выключает автозапуск и возвращает результат операции.

    Ярлык пересоздаётся, только если его нет или изменились параметры запуска
    (например, приложение перенесли в другую папку). Самолечение сохраняется,
    но лишний вызов PowerShell при каждом старте убран.
    """
    import json

    lnk = _autostart_shortcut_path()
    meta_path = _autostart_meta_path()
    if not enabled:
        if not remove_shortcut(lnk):
            return False
        try:
            if os.path.isfile(meta_path):
                os.remove(meta_path)
        except OSError as e:
            log.error(t("log.shortcut_remove_failed"), meta_path, e)
            return False
        return True

    params = _autostart_params()
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        saved = None
    if os.path.isfile(lnk) and saved == params:
        return True

    if not create_shortcut(lnk, params["target"], params["args"], params["workdir"],
                           icon=params["icon"], description=params["description"]):
        return False
    try:
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(params, f, ensure_ascii=False, sort_keys=True)
    except OSError as e:
        log.warning(t("log.autostart_meta_fail"), e)
    return True


def create_desktop_shortcut() -> bool:
    lnk = os.path.join(desktop_dir(), "Koala Time.lnk")
    target, args, workdir = _launch_params()
    return create_shortcut(lnk, target, args, workdir, icon=paths.icon_ico(),
                           description=t("shortcut.desktop.description"))


def open_folder(path: str) -> None:
    try:
        os.makedirs(path, exist_ok=True)
        os.startfile(path)  # noqa: S606 — только Windows, путь из конфигурации приложения
    except OSError as e:
        log.error(t("log.open_folder_failed"), path, e)


def clean_pycache() -> int:
    """Удаляет папки __pycache__ проекта (venv не затрагивается).

    Гарантирует, что после правок исходного кода всегда выполняется свежий код.
    Возвращает количество удалённых папок.
    """
    import shutil

    removed = 0
    for dirpath, dirnames, _files in os.walk(paths.base_dir()):
        if "venv" in dirnames:
            dirnames.remove("venv")  # не спускаемся в виртуальное окружение
        if "__pycache__" in dirnames:
            target = os.path.join(dirpath, "__pycache__")
            try:
                shutil.rmtree(target)
                removed += 1
                log.info(t("log.cache_cleaned"), target)
            except OSError as e:
                log.warning(t("log.cache_clean_failed"), target, e)
    return removed
