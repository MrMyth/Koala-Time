"""Пути проекта. Все пользовательские данные хранятся внутри папки приложения (портативный режим)."""
import os
import sys


def base_dir() -> str:
    """Корневая папка приложения (работает и из исходников, и после сборки в EXE).

    Тесты и вспомогательные скрипты задают переменную окружения KOALA_HOME,
    чтобы хранилище целиком уходило в изолированную папку и реальные данные
    пользователя никогда не затрагивались.
    """
    override = os.environ.get("KOALA_HOME")
    if override:
        return override
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sub(*parts: str) -> str:
    return os.path.join(base_dir(), *parts)


def data_dir() -> str: return _sub("data")
def settings_dir() -> str: return _sub("settings")
def sounds_dir() -> str: return _sub("sounds")
def logs_dir() -> str: return _sub("logs")
def backups_dir() -> str: return _sub("backups")
def assets_dir() -> str: return _sub("assets")

def alarms_json() -> str: return _sub("data", "alarms.json")
def settings_json() -> str: return _sub("settings", "config.json")
def main_py() -> str: return _sub("main.py")
def icon_png() -> str: return _sub("assets", "koala.png")
def icon_ico() -> str: return _sub("assets", "koala.ico")


def ensure_dirs() -> None:
    for d in (data_dir(), settings_dir(), sounds_dir(), logs_dir(), backups_dir(), assets_dir()):
        os.makedirs(d, exist_ok=True)


def list_sounds() -> list:
    """Список доступных WAV-файлов в папке sounds (без пути)."""
    try:
        return sorted(
            f for f in os.listdir(sounds_dir())
            if f.lower().endswith(".wav") and os.path.isfile(os.path.join(sounds_dir(), f))
        )
    except OSError:
        return []
