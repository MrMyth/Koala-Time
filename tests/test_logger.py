"""Проверка отдельной папки журналов и очистки старых ротационных копий."""
import logging
import os
import sys
import tempfile
import unittest
from logging.handlers import RotatingFileHandler
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import logger as logger_module
from app.i18n import EN, RU


class LoggerCleanupTests(unittest.TestCase):
    def setUp(self):
        self._home = tempfile.TemporaryDirectory(prefix="koala_test_logger_")
        self.addCleanup(self._home.cleanup)
        self.logs_dir = os.path.join(self._home.name, "logs")
        os.makedirs(self.logs_dir)
        self.now = 1_800_000_000
        logs_patch = patch.object(logger_module, "logs_dir", return_value=self.logs_dir)
        logs_patch.start()
        self.addCleanup(logs_patch.stop)
        time_patch = patch.object(logger_module.time, "time", return_value=self.now)
        time_patch.start()
        self.addCleanup(time_patch.stop)

    def _file(self, name, age_days):
        path = os.path.join(self.logs_dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(name)
        timestamp = self.now - age_days * 24 * 60 * 60
        os.utime(path, (timestamp, timestamp))
        return path

    def test_cleanup_removes_only_old_rotated_logs(self):
        active = self._file("app.log", 40)
        old = self._file("app.log.1", 40)
        boundary = self._file("app.log.2", 14)
        fresh = self._file("app.log.3", 1)
        unrelated = self._file("other.log", 40)

        self.assertEqual(logger_module.cleanup_old_logs(), 1)

        self.assertFalse(os.path.exists(old))
        for path in (active, boundary, fresh, unrelated):
            self.assertTrue(os.path.exists(path), path)
        self.assertTrue(os.path.isfile(os.path.join(self.logs_dir, ".log-cleanup")))

    def test_cleanup_runs_at_most_once_every_two_weeks(self):
        marker = self._file(".log-cleanup", 13)
        old = self._file("app.log.1", 40)
        self.assertEqual(logger_module.cleanup_old_logs(), 0)
        self.assertTrue(os.path.exists(old))

        recent = self.now - 15 * 24 * 60 * 60
        os.utime(marker, (recent, recent))
        self.assertEqual(logger_module.cleanup_old_logs(), 1)
        self.assertFalse(os.path.exists(old))

    def test_failed_deletion_is_reported_and_retried(self):
        old = self._file("app.log.1", 40)
        with patch.object(logger_module.os, "remove", side_effect=OSError("locked")), \
                patch.object(logger_module.log, "warning") as warning:
            self.assertEqual(logger_module.cleanup_old_logs(), 0)
        self.assertTrue(os.path.exists(old))
        self.assertFalse(os.path.exists(os.path.join(self.logs_dir, ".log-cleanup")))
        warning.assert_called_once()

    def test_setup_uses_logs_folder_and_checks_cleanup_once(self):
        root = logging.getLogger()
        old_handlers = root.handlers[:]
        old_level = root.level
        old_hook = sys.excepthook
        old_initialized = logger_module._initialized

        def restore():
            for handler in root.handlers[:]:
                if handler not in old_handlers:
                    root.removeHandler(handler)
                    handler.close()
            root.setLevel(old_level)
            sys.excepthook = old_hook
            logger_module._initialized = old_initialized

        self.addCleanup(restore)
        logger_module._initialized = False
        with patch.object(sys, "frozen", True, create=True), \
                patch.object(logger_module, "cleanup_old_logs", return_value=0) as cleanup:
            logger_module.setup_logging()
            logger_module.setup_logging()

        cleanup.assert_called_once_with()
        file_handlers = [handler for handler in root.handlers
                         if isinstance(handler, RotatingFileHandler)
                         and handler not in old_handlers]
        self.assertEqual(len(file_handlers), 1)
        self.assertEqual(file_handlers[0].baseFilename,
                         os.path.join(self.logs_dir, "app.log"))

    def test_cleanup_messages_exist_in_both_languages(self):
        for key in ("log.old_logs_cleaned", "log.old_logs_cleanup_failed"):
            self.assertIn(key, RU)
            self.assertIn(key, EN)
            self.assertEqual(RU[key].count("%s"), EN[key].count("%s"))


if __name__ == "__main__":
    unittest.main()
