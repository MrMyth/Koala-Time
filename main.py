"""Точка входа Koala Time."""
import sys

from app.paths import ensure_dirs
from app.logger import setup_logging, get_logger
from app.i18n import install_qt_translations, set_language, t


def main() -> int:
    ensure_dirs()
    setup_logging()
    log = get_logger()

    from app import paths, system
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QMessageBox

    app = QApplication(sys.argv)
    app.setApplicationName(system.APP_DISPLAY_NAME)
    app.setQuitOnLastWindowClosed(False)  # закрытие окна не завершает приложение (трей)

    # Lock должен быть захвачен до ConfigStore и любых операций, меняющих данные.
    from app.instance import SingleInstance
    single = SingleInstance()
    if single.is_already_running():
        log.info(t("log.already_running"))
        return 0

    win = None
    show_requested = False

    def _on_second_instance() -> None:
        nonlocal show_requested
        if win is None:
            show_requested = True
        else:
            win.on_second_instance_show()

    listener_started = single.start_listening(_on_second_instance)

    try:
        from app.storage import AlarmsStore, ConfigStore
        try:
            config = ConfigStore(paths.settings_json())
        except OSError:
            set_language("ru")
            install_qt_translations(app)
            QMessageBox.critical(None, t("recovery.title"), t("recovery.read_error"))
            return 0

        # Язык нужен до первых сообщений и Qt-переводов; после QApplication
        # переводы можно установить в приложение.
        set_language(str(config.get("language", "ru")))
        install_qt_translations(app)
        if config.last_recovery == "bak":
            QMessageBox.warning(None, t("recovery.title"), t("recovery.config_bak"))
            log.warning(t("log.config_from_bak"))
        elif config.last_recovery == "corrupt":
            QMessageBox.warning(None, t("recovery.title"), t("recovery.config_empty"))
            log.warning(t("log.config_defaults_after_failure"))
        if not listener_started:
            QMessageBox.warning(None, t("recovery.title"), t("recovery.instance_error"))
        log.info(t("log.start"))

        # Свой AppUserModelID: иначе панель задач показывает иконку python.exe
        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(system.APP_USER_MODEL_ID)
            except Exception as e:
                log.warning(t("log.app_id_fail"), e)

        try:
            alarms = AlarmsStore(paths.alarms_json(), paths.backups_dir())
            alarms.load()
        except OSError:
            QMessageBox.critical(None, t("recovery.title"), t("recovery.read_error"))
            return 0

        if alarms.last_recovery == "bak":
            QMessageBox.warning(None, t("recovery.title"), t("recovery.bak"))
            log.warning(t("log.alarms_from_bak"))
        elif alarms.last_recovery == "empty":
            QMessageBox.warning(None, t("recovery.title"), t("recovery.empty"))
            log.warning(t("log.empty_after_crash"))

        from app.engine import AlarmEngine
        from app.sound import SoundEngine
        from app.ui.theme import apply_theme, ensure_icon_files
        from app.ui.main_window import MainWindow
        from app.ui.tray import TrayController

        apply_theme(app)
        ensure_icon_files()  # assets/koala.ico для ярлыков и уведомлений (у EXE генерируется сама)

        if not system.ensure_autostart(bool(config.get("autostart"))):
            log.warning(t("log.autostart_sync_failed"))
        system.register_app_identity()  # «Koala Time» вместо «Koala.Time.App» в уведомлениях

        engine = AlarmEngine(alarms, config)
        sound = SoundEngine()
        win = MainWindow(alarms, config, engine, sound)
        engine.fireGroup.connect(win.on_fire_group)

        try:
            tray = TrayController(win, config, alarms)
        except RuntimeError as e:
            tray = None
            log.error(t("log.tray_unavailable"), e)
        win.set_tray(tray)
        win.show()
        if show_requested:
            win.on_second_instance_show()
        engine.start()

        # «сворачивать в трей после запуска»: окно показывается и тут же уходит в трей
        # (если трей недоступен — окно остаётся видимым, приложение не потеряется)
        if bool(config.get("start_to_tray")) and tray is not None and tray.available:
            QTimer.singleShot(0, win.hide)
            log.info(t("log.minimized_on_start"))
            tray.notify(t("app.name"), t("notify.started"))
        log.info(t("log.main_ready"))

        def _on_quit() -> None:
            sound.stop_all()
            engine.stop()
            engine.flush()
            log.info(t("log.stop"))

        app.aboutToQuit.connect(_on_quit)
        return app.exec()
    finally:
        single.release()
        app.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
