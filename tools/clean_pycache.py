"""Localized command-line wrapper for app.system.clean_pycache."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import paths, system
from app.i18n import set_language, t
from app.storage import ConfigStore


def main() -> None:
    paths.ensure_dirs()
    set_language(str(ConfigStore(paths.settings_json()).get("language", "ru")))
    removed = system.clean_pycache()
    if removed:
        print(t("settings.cache.done", count=removed))
    else:
        print(t("settings.cache.clean"))


if __name__ == "__main__":
    main()
