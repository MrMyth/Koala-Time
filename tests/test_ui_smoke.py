"""UI smoke-тест без реального трея и вывода звука на устройство.

Запуск: venv/Scripts/python.exe tests/test_ui_smoke.py
"""
import gc
import os
import shutil
import sys
import tempfile
import wave
from datetime import datetime, timedelta
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class FakeTray:
    """Доступный путь уведомлений для offscreen-проверки без QSystemTrayIcon."""

    def __init__(self, can_notify=True):
        self.available = True
        self.can_notify = can_notify
        self.messages = []
        self.silent = None

    def notify(self, title, text):
        self.messages.append((title, text))
        return self.can_notify

    def sync_silent(self, value):
        self.silent = bool(value)


def write_wav(path):
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(8000)
        wav.writeframes(b"\x00\x00" * 800)


def main():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    with tempfile.TemporaryDirectory(prefix="koala_test_ui_") as home:
        os.environ["KOALA_HOME"] = home

        from PySide6.QtCore import QCoreApplication, QEvent, QTimer
        from PySide6.QtWidgets import QApplication, QDialog, QLabel, QMessageBox
        from shiboken6 import isValid

        from app import paths
        from app.engine import AlarmEngine
        from app.i18n import set_language, t
        from app.models import Alarm
        from app.sound import SoundEngine
        from app.storage import AlarmsStore, ConfigStore

        app = QApplication.instance() or QApplication([])
        app.setQuitOnLastWindowClosed(False)
        paths.ensure_dirs()
        set_language("ru")

        from app.ui.theme import app_icon, apply_theme, koala_pixmap
        from app.ui.main_window import MainWindow
        from app.ui import main_window as main_window_ui
        from app.ui.tray import TrayController
        from app.ui import tray as tray_module
        from app.ui.alarm_dialog import AlarmDialog
        from app.ui.settings_dialog import SettingsDialog
        from app.ui.widgets import AlarmCard
        from app.instance import SingleInstance
        from app import instance as instance_module

        apply_theme(app)
        assert not koala_pixmap(32).isNull()
        print("ok: тема и значок")

        config = ConfigStore(paths.settings_json())
        alarms = AlarmsStore(paths.alarms_json(), paths.backups_dir())
        alarms.load()
        engine = AlarmEngine(alarms, config)
        sound = SoundEngine()
        win = MainWindow(alarms, config, engine, sound)
        engine.fireGroup.connect(win.on_fire_group)
        dialogs = []
        tray = None
        available_tray = None

        def close_rings():
            for ring in list(win._rings.values()):
                ring.close()
            app.processEvents()
            assert win._rings == {}, "окно срабатывания не закрылось"

        try:
            # Пустая папка звуков всё равно должна позволять явно выбрать «Без звука».
            empty_dialog = AlarmDialog(parent=win, sound=sound, alarms=alarms)
            dialogs.append(empty_dialog)
            assert empty_dialog.sound_combo.count() >= 1
            assert empty_dialog.sound_combo.currentData() == ""
            assert empty_dialog.sound_combo.findData("") >= 0
            empty_dialog.sound_combo.setCurrentIndex(0)
            assert empty_dialog.build_alarm().sound == ""
            print("ok: пустая папка звуков с явным пунктом «Без звука»")

            # Настоящий маленький WAV и заведомо неподходящие файлы.
            sounds_dir = paths.sounds_dir()
            wav_path = os.path.join(sounds_dir, "test_tone.wav")
            second_wav = os.path.join(sounds_dir, "second.wav")
            write_wav(wav_path)
            write_wav(second_wav)
            outside_wav = os.path.join(home, "outside.wav")
            write_wav(outside_wav)
            nested_dir = os.path.join(sounds_dir, "nested")
            os.makedirs(nested_dir)
            shutil.copyfile(wav_path, os.path.join(nested_dir, "test_tone.wav"))
            with open(os.path.join(sounds_dir, "not_audio.mp3"), "wb") as f:
                f.write(b"not a wav")
            assert paths.list_sounds() == ["second.wav", "test_tone.wav"]

            # Добавление/редактирование карточки и конструкторы диалогов.
            soon = (datetime.now() + timedelta(minutes=10)).replace(second=0, microsecond=0)
            a = Alarm(name="Тест карточки", type="weekly", days=[0, 1, 2],
                      time=soon.strftime("%H:%M"), volume=42, sound="test_tone.wav")
            alarms.add(a)
            win.rebuild()
            assert win._card_for(a.id) is not None, "карточка не появилась"

            with patch.object(alarms, "update", side_effect=OSError("disk full")), \
                    patch.object(main_window_ui.QMessageBox, "warning") as warning:
                win._on_toggle(a.id, False)
            assert a.enabled is True, "ошибка записи изменила будильник в памяти"
            warning.assert_called_once()
            print("ok: ошибка сохранения переключателя откатывает состояние")

            card = AlarmCard(a)
            card.refresh(a, datetime.now())
            dlg1 = AlarmDialog(parent=win, sound=sound, alarms=alarms)
            dlg2 = AlarmDialog(alarm=a, parent=win, sound=sound, alarms=alarms)
            sd = SettingsDialog(config, alarms, win, parent=win)
            dialogs.extend((dlg1, dlg2, sd))
            assert dlg1.sound_combo.findData("test_tone.wav") >= 0
            print("ok: карточка и диалоги с валидным WAV")

            for existing in (empty_dialog, dlg1, dlg2, sd):
                existing.close()
                existing.deleteLater()
            app.processEvents()
            for _ in range(3):
                temporary = AlarmDialog(parent=win, sound=sound, alarms=alarms)
                temporary.close()
                temporary.deleteLater()
            temporary_settings = SettingsDialog(config, alarms, win, parent=win)
            temporary_settings.close()
            temporary_settings.deleteLater()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            assert win.findChildren(AlarmDialog) == [], "AlarmDialog накапливаются после очистки"
            assert win.findChildren(SettingsDialog) == [], "SettingsDialog накапливаются после очистки"
            print("ok: закрытые диалоги удаляются после явной очистки")

            modal_alarm = AlarmDialog(parent=win, sound=sound, alarms=alarms)
            modal_alarm.name_edit.setText("Modal alarm")
            QTimer.singleShot(0, modal_alarm.accept)
            assert modal_alarm.exec() == QDialog.DialogCode.Accepted
            assert modal_alarm.build_alarm().name == "Modal alarm"
            modal_alarm.deleteLater()

            modal_settings = SettingsDialog(config, alarms, win, parent=win)
            QTimer.singleShot(0, modal_settings.accept)
            assert modal_settings.exec() == QDialog.DialogCode.Accepted
            modal_settings.deleteLater()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            print("ok: exec() возвращает живой диалог для чтения результата")

            def accept_new_dialog(**kwargs):
                dialog = AlarmDialog(**kwargs)
                dialog.name_edit.setText("Added alarm")
                QTimer.singleShot(0, dialog.accept)
                return dialog

            with patch.object(main_window_ui, "AlarmDialog", side_effect=accept_new_dialog):
                win.add_alarm()
            added = next(item for item in alarms.alarms if item.name == "Added alarm")
            assert alarms.get(added.id) is not None

            def accept_edit_dialog(**kwargs):
                dialog = AlarmDialog(**kwargs)
                dialog.name_edit.setText("Edited alarm")
                QTimer.singleShot(0, dialog.accept)
                return dialog

            with patch.object(main_window_ui, "AlarmDialog", side_effect=accept_edit_dialog):
                win.edit_alarm(added.id)
            assert alarms.get(added.id).name == "Edited alarm"
            alarms.remove(added.id)
            win.rebuild()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            print("ok: добавление и редактирование через модальный диалог")

            # Завершённый разовый будильник не реактивируется простым переименованием.
            done_alarm = Alarm(
                name="Старое имя", type="once", date="2026-11-18", time="09:00",
                sound="test_tone.wav", status="done", last_fired="2026-11-18T09:00:00",
            )
            done_dialog = AlarmDialog(alarm=done_alarm, parent=win, sound=sound, alarms=alarms)
            dialogs.append(done_dialog)
            done_dialog.name_edit.setText("Новое имя")
            done_dialog.apply_to(done_alarm)
            assert done_alarm.name == "Новое имя"
            assert done_alarm.status == "done", "завершённый разовый будильник реактивирован"
            assert done_alarm.last_fired == "2026-11-18T09:00:00"
            print("ok: переименование не реактивирует завершённый разовый будильник")

            preview = AlarmDialog(parent=win, sound=sound, alarms=alarms)
            dialogs.append(preview)
            preview.sound_combo.setCurrentIndex(preview.sound_combo.findData("test_tone.wav"))
            with patch.object(sound, "play", return_value=True), \
                    patch.object(sound, "stop") as stop:
                preview._on_preview()
                assert preview._previewing is True
                assert preview.preview_btn.text() == t("alarmdlg.preview.stop")
                preview.type_combo.setCurrentIndex(preview.type_combo.findData("once"))
                preview.date_edit.setDate(preview.date_edit.minimumDate())
                preview.time_edit.setTime(preview.time_edit.minimumTime())
                with patch.object(AlarmDialog, "_check_duplicate", return_value=True), \
                        patch("app.ui.alarm_dialog.QMessageBox.question",
                              return_value=QMessageBox.StandardButton.No):
                    preview._on_save()
                assert preview._previewing is False
                assert preview.preview_btn.text() == t("alarmdlg.preview")
                stop.assert_called_with("preview")
            preview.close()
            print("ok: отмена сохранения сбрасывает состояние Preview")

            # Звук принимает только базовые WAV; все отклонённые пути безопасны
            # и проверяются без обращения к аудиоустройству.
            playback_errors = []
            sound.playbackError.connect(
                lambda key, message: playback_errors.append((key, message)))
            for invalid in ("../outside.wav", "nested/test_tone.wav",
                            "not_audio.mp3", "missing.wav"):
                assert sound.play("invalid", invalid, 50) is False, invalid
            assert len(playback_errors) == 4, playback_errors
            assert all(len(item) == 2 and all(isinstance(part, str) and part for part in item)
                       for item in playback_errors)
            print("ok: SoundEngine отклоняет не базовые WAV и Signal(str, str)")

            # Offscreen-трей недоступен: конструктор или notify бросают RuntimeError.
            # Уведомление-only при этом обязано открыть fallback-окно.
            try:
                tray = TrayController(win, config, alarms)
            except RuntimeError:
                tray = None
            if tray is not None:
                assert tray.available is False, "offscreen не должен считаться доступным треем"
                assert tray.can_notify is False
                try:
                    tray.notify("Тест", "Без трея")
                except RuntimeError:
                    pass
                else:
                    raise AssertionError("notify без трея должен бросить RuntimeError")
            win.set_tray(tray)
            fallback_entry = {
                "alarm_id": "fallback", "name": "Fallback", "when": datetime.now(),
                "sound": "test_tone.wav", "volume": 50,
                "silent": True, "notify_only": True, "missed": False, "snoozed": False,
            }
            win.on_fire_group([fallback_entry])
            app.processEvents()
            assert len(win._rings) == 1, "notify_only без трея не открыл fallback-окно"
            close_rings()
            print("ok: недоступный трей и fallback notify_only в окно")

            # Контракт available/can_notify проверяем без настоящего системного трея.
            with patch.object(tray_module.QSystemTrayIcon, "isSystemTrayAvailable", return_value=True), \
                    patch.object(tray_module.QSystemTrayIcon, "supportsMessages", return_value=True):
                available_tray = TrayController(win, config, alarms)
                assert available_tray.available is True
                assert available_tray.can_notify is True
                with patch.object(tray_module.QSystemTrayIcon, "isSystemTrayAvailable", return_value=False):
                    assert available_tray.available is False
                    assert available_tray.can_notify is False
            available_tray.tray.hide()
            print("ok: TrayController перепроверяет available/can_notify")

            # Доступный уведомитель подменён FakeTray, реальные всплывающие окна не нужны.
            fake_tray = FakeTray(can_notify=True)
            win.set_tray(fake_tray)
            with patch.object(sound, "play", return_value=True) as play:
                win.on_fire_group([fallback_entry])
                app.processEvents()
                assert win._rings == {}, "доступный трей не должен открывать окно"
                assert len(fake_tray.messages) == 1
                play.assert_not_called()

                audible_notify = dict(fallback_entry, alarm_id="notify", silent=False)
                win.on_fire_group([audible_notify])
                app.processEvents()
                assert len(fake_tray.messages) == 2
                play.assert_called_once()
                assert play.call_args.kwargs.get("loops") == 3
            print("ok: путь уведомления через FakeTray can_notify=True")

            fake_tray.can_notify = False
            with patch.object(sound, "play", return_value=True) as play:
                win.on_fire_group([dict(fallback_entry, alarm_id="notify-failed",
                                        silent=False, notify_only=True)])
                app.processEvents()
                assert len(win._rings) == 1, "неудачное уведомление не открыло fallback-окно"
                play.assert_called_once()
                close_rings()
            fake_tray.can_notify = True
            print("ok: notify=False открывает fallback-окно без потери будильника")

            config.set("close_action", "tray")
            fake_tray.available = False
            win.show()
            with patch.object(main_window_ui.QApplication, "quit") as quit_app:
                win.close()
            assert not win.isVisible(), "окно скрылось при недоступном трее"
            quit_app.assert_called_once()
            fake_tray.available = True
            win.show()
            print("ok: закрытие при недоступном трее завершает приложение")

            # Выбирается самый громкий не silented-сигнал, а не общий максимум.
            group = [
                dict(fallback_entry, alarm_id="silent-loud", name="Тихий громкий",
                     volume=95, silent=True, sound="second.wav", notify_only=False),
                dict(fallback_entry, alarm_id="audible-medium", name="Слышимый средний",
                     volume=60, silent=False, sound="test_tone.wav", notify_only=False),
                dict(fallback_entry, alarm_id="audible-low", name="Слышимый тихий",
                     volume=20, silent=False, sound="second.wav", notify_only=False),
            ]
            with patch.object(sound, "play", return_value=True) as play:
                win.on_fire_group(group)
                app.processEvents()
                play.assert_called_once()
                args = play.call_args.args
                assert args[1] == "test_tone.wav", f"выбран неверный звук: {args}"
                assert args[2] == 60
                assert len(win._rings) == 1
                close_rings()
            print("ok: выбор звука среди non-silent записей")

            # Асинхронная ошибка воспроизведения должна дойти до уже открытого RingWindow.
            playback_errors.clear()
            error_filename = "test_tone.wav"
            with patch.object(sound, "play", return_value=True) as play:
                win.on_fire_group([dict(fallback_entry, alarm_id="sound-error",
                                        silent=False, notify_only=False)])
                app.processEvents()
            play.assert_called_once()
            playback_key = play.call_args.args[0]
            assert len(win._rings) == 1
            ring = next(iter(win._rings.values()))
            assert not any(t("ring.sound_error") in label.text()
                           for label in ring.findChildren(QLabel))
            sound.playbackError.emit(playback_key, error_filename)
            app.processEvents()
            assert len(playback_errors) == 1
            assert playback_errors[0] == (playback_key, error_filename)
            label_texts = [label.text() for label in ring.findChildren(QLabel)]
            assert any(t("ring.sound_error") in text for text in label_texts), \
                "playbackError не дошёл до RingWindow"
            close_rings()
            print("ok: ошибка звука доходит до RingWindow")

            # Первый экземпляр удерживает lock, второй его видит, release освобождает.
            lock_key = f"KoalaTimeTest-{os.getpid()}-{id(object())}"
            with patch.object(instance_module, "KEY", lock_key):
                first = SingleInstance()
                second = SingleInstance()
                try:
                    assert first.is_already_running() is False, "первый экземпляр не захватил lock"
                    first.start_listening(lambda: None)
                    assert second.is_already_running() is True
                    first.release()
                    app.processEvents()
                    assert second.is_already_running() is False, "lock не освобождён"
                finally:
                    second.release()
                    first.release()
            print("ok: SingleInstance lock и release")

            home_a = os.path.join(home, "copy-a")
            home_b = os.path.join(home, "copy-b")
            portable_a = portable_b = None
            try:
                with patch.dict(os.environ, {"KOALA_HOME": home_a}):
                    paths.ensure_dirs()
                    portable_a = SingleInstance()
                    assert portable_a.is_already_running() is False
                    assert portable_a.start_listening(lambda: None) is True
                with patch.dict(os.environ, {"KOALA_HOME": home_b}):
                    paths.ensure_dirs()
                    portable_b = SingleInstance()
                    assert portable_b.is_already_running() is False
                    assert portable_b.start_listening(lambda: None) is True
                assert portable_a._key != portable_b._key, "IPC не разделён по папкам данных"
            finally:
                if portable_b is not None:
                    portable_b.release()
                if portable_a is not None:
                    portable_a.release()
            print("ok: отдельные копии с разными данными не перехватывают IPC")

            with patch.object(instance_module, "settings_dir", return_value=r"C:\Koala\Data"):
                upper = SingleInstance()
            with patch.object(instance_module, "settings_dir", return_value=r"c:\koala\data"):
                lower = SingleInstance()
            assert upper._key == lower._key, "IPC зависит от регистра пути Windows"
            print("ok: IPC не зависит от регистра пути Windows")

            assert not app_icon().isNull()
            print("SMOKE OK: интерфейс работает без реального трея и звука")
        finally:
            close_rings()
            sound.stop_all()
            for dialog in dialogs:
                if isValid(dialog):
                    dialog.close()
            app.processEvents()
            if tray is not None:
                tray.tray.hide()
            if available_tray is not None:
                available_tray.tray.hide()
                available_tray.tray.deleteLater()
            win.hide()
            win.deleteLater()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            app.processEvents()
            gc.collect()
            app.shutdown()


if __name__ == "__main__":
    main()
