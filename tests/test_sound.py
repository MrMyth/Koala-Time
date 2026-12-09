"""Регрессионные проверки контракта QSoundEffect без аудиоустройства."""
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QCoreApplication, QObject, Signal

from app import paths
from app.sound import SoundEngine
from app import sound as sound_module

qt_app = QCoreApplication.instance() or QCoreApplication([])


class FakeEffect(QObject):
    statusChanged = Signal()
    Ready = 0
    Error = 1
    Infinite = SimpleNamespace(value=-2)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._status = self.Ready
        self._source = None
        self._volume = None
        self._loop_count = None
        self.played = 0

    def setSource(self, source):
        self._source = source

    def setVolume(self, volume):
        self._volume = volume

    def setLoopCount(self, count):
        self._loop_count = count

    def status(self):
        return self._status

    def play(self):
        self.played += 1

    def stop(self):
        pass


class ErrorEffect(FakeEffect):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._status = self.Error


class SoundContractTests(unittest.TestCase):
    def setUp(self):
        self._home = tempfile.TemporaryDirectory(prefix="koala_test_sound_")
        self.addCleanup(self._home.cleanup)
        env = patch.dict(os.environ, {"KOALA_HOME": self._home.name})
        env.start()
        self.addCleanup(env.stop)
        paths.ensure_dirs()
        self.wav_path = os.path.join(paths.sounds_dir(), "test.wav")
        with open(self.wav_path, "wb") as f:
            f.write(b"fake wav")
        self.sound = SoundEngine()
        self.addCleanup(self.sound.stop_all)

    def test_infinite_and_finite_loops_use_integer_counts(self):
        with patch.object(sound_module, "QSoundEffect", FakeEffect):
            self.assertTrue(self.sound.play("ring", "test.wav", 55))
            effect = self.sound._effects["ring"]
            self.assertEqual(effect._loop_count, -2)
            self.assertEqual(effect._volume, 0.55)
            self.assertEqual(effect.played, 1)

            self.assertTrue(self.sound.play("notify", "test.wav", 80, loops=3))
            effect = self.sound._effects["notify"]
            self.assertEqual(effect._loop_count, 3)

    def test_status_changed_without_arguments_replays_ready_effect(self):
        with patch.object(sound_module, "QSoundEffect", FakeEffect):
            self.assertTrue(self.sound.play("ring", "test.wav", 50))
            effect = self.sound._effects["ring"]
            self.assertEqual(effect.played, 1)
            effect.statusChanged.emit()
            self.assertEqual(effect.played, 2)

    def test_immediate_error_returns_false_and_emits_once(self):
        errors = []
        self.sound.playbackError.connect(lambda key, filename: errors.append((key, filename)))
        with patch.object(sound_module, "QSoundEffect", ErrorEffect):
            self.assertFalse(self.sound.play("ring", "test.wav", 50))

        self.assertEqual(errors, [("ring", "test.wav")])
        self.assertNotIn("ring", self.sound._effects)


if __name__ == "__main__":
    unittest.main()
