"""Воспроизведение WAV-файлов из папки sounds через QSoundEffect."""
import os

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import QSoundEffect

from .i18n import t
from .logger import get_logger
from .paths import sounds_dir

log = get_logger()


class SoundEngine(QObject):
    """Каждый источник звука адресуется ключом: ring:<id> — окно срабатывания, preview — прослушивание."""
    playbackError = Signal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._effects = {}
        self._filenames = {}

    @staticmethod
    def _sound_path(filename: str):
        """Вернуть безопасный путь только для базового имени WAV внутри sounds_dir."""
        if not isinstance(filename, str) or not filename:
            return None
        if filename != os.path.basename(filename) or "/" in filename or "\\" in filename:
            return None
        if os.path.isabs(filename) or os.path.splitdrive(filename)[0]:
            return None
        if os.path.splitext(filename)[1].lower() != ".wav":
            return None

        base = os.path.realpath(sounds_dir())
        path = os.path.realpath(os.path.join(base, filename))
        try:
            if os.path.commonpath((os.path.normcase(base), os.path.normcase(path))) != os.path.normcase(base):
                return None
        except ValueError:
            return None
        return path

    def _fail(self, key: str, filename: str, path, error) -> bool:
        log.error(t("log.play_error"), path, error)
        self.stop(key)
        self.playbackError.emit(key, filename)
        return False

    def play(self, key: str, filename: str, volume_percent: int, loops: int = None) -> bool:
        """loops=None — бесконечный повтор; целое число — ограниченное количество повторов."""
        self.stop(key)
        if not isinstance(filename, str) or not filename:
            return False

        path = self._sound_path(filename)
        if path is None:
            return self._fail(key, filename, filename, t("log.sound_invalid_path"))
        if not os.path.isfile(path):
            log.error(t("log.sound_missing"), path)
            self.playbackError.emit(key, filename)
            return False

        try:
            vol = max(0.0, min(1.0, volume_percent / 100.0))
            fx = QSoundEffect(self)
            # Регистрируем эффект до подключения statusChanged: обработчик
            # всегда может проверить, принадлежит ли ему этот key.
            self._effects[key] = fx
            self._filenames[key] = filename
            fx.setSource(QUrl.fromLocalFile(path))
            fx.setVolume(vol)
            loop_count = QSoundEffect.Infinite.value
            if loops is not None:
                loop_count = max(1, int(loops))
            fx.setLoopCount(loop_count)
            fx.statusChanged.connect(lambda *_status, effect=fx: self._on_status(key, effect))
            if fx.status() == QSoundEffect.Ready:
                fx.play()
            elif fx.status() == QSoundEffect.Error:
                self._on_status(key, fx)
                return False
            return True
        except Exception as e:
            return self._fail(key, filename, path, e)

    def _on_status(self, key: str, effect=None) -> None:
        fx = effect if effect is not None else self._effects.get(key)
        if fx is None or self._effects.get(key) is not fx:
            return
        if fx.status() == QSoundEffect.Ready:
            fx.play()
        elif fx.status() == QSoundEffect.Error:
            filename = self._filenames.get(key, "")
            log.error(t("log.play_error_generic"), key)
            self.stop(key)
            self.playbackError.emit(key, filename)

    def set_volume(self, key: str, volume_percent: int) -> None:
        fx = self._effects.get(key)
        if fx is not None:
            fx.setVolume(max(0.0, min(1.0, volume_percent / 100.0)))

    def stop(self, key: str) -> None:
        fx = self._effects.pop(key, None)
        self._filenames.pop(key, None)
        if fx is not None:
            try:
                fx.stop()
                fx.deleteLater()
            except Exception:
                pass

    def stop_all(self) -> None:
        for key in list(self._effects):
            self.stop(key)
