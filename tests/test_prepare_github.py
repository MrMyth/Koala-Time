"""Safety checks for tools/prepare_github.py."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.prepare_github import prepare_github


class PrepareGithubTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="koala_prepare_github_")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.source = self.tmp / "source"
        self.output = self.tmp / "published"
        self.source.mkdir()

    def _write(self, rel: str, content: str | bytes = "x") -> Path:
        path = self.source / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        return path

    def test_copies_safe_source_and_removes_dangerous_runtime_and_secrets(self):
        safe_files = {
            "main.py": "print('hello')\n",
            "app/i18n.py": 'RU = {"x": "y"}\nEN = {"x": "y"}\n',
            "README.md": "# Koala Time\n",
            "sounds/koala_default.wav": b"RIFF safe fake wav",
            "assets/koala.png": b"\x89PNG\r\n\x1a\n",
            "docs/ТЗ.md": "# ТЗ\n",
        }
        for rel, content in safe_files.items():
            self._write(rel, content)

        dangerous = [
            ".env", ".env.local", ".env.production",
            ".gitignore", ".git/config", ".git/hooks/pre-commit",
            ".vscode/settings.json", ".idea/workspace.xml",
            "secrets.pem", "secrets.key", "private_key.pem", "id_rsa", "id_ed25519",
            "credentials.json", "token.txt", "passwords.json",
            ".aws/credentials", ".ssh/config",
            "settings/config.json", "settings/config.json.bak",
            "settings/config.json.corrupt-100", "settings/instance.lock",
            "settings/autostart.lnk.meta",
            "data/alarms.json", "data/alarms.json.bak", "data/alarms.json.corrupt-100",
            "backups/alarms_backup_20260101_000000.json",
            "logs/app.log", "logs/app.log.1", "logs/app.log.2", "logs/.log-cleanup",
            "venv/Scripts/python.exe", ".venv/pyvenv.cfg",
            "__pycache__/main.cpython-314.pyc", "app/__pycache__/x.pyc",
            "build/Koala Time/Koala Time.exe", "dist/Koala Time.exe",
            ".pytest_cache/v/cache/nodeids", ".mypy_cache/cache",
            "alarms.json.tmp", "alarms.json.bak", "alarms.json.corrupt-123",
            "Koala Time.lnk", "koala_settings.json",
            "app.log", "app.log.1", "app.log.2",
            "database.sqlite", "database.sqlite3", "database.db",
            "archive.zip", "archive.7z", "archive.tar.gz",
        ]
        for rel in dangerous:
            content: str | bytes = b"binary" if rel.endswith((".exe", ".png", ".wav")) else "local secret"
            self._write(rel, content)

        report = prepare_github(self.source, self.output)

        for rel in safe_files:
            self.assertTrue((self.output / rel).is_file(), rel)
            self.assertEqual((self.source / rel).exists(), True)
        self.assertTrue(report.copied)

        published_paths = {p.relative_to(self.output).as_posix() for p in self.output.rglob("*") if p.is_file()}
        for rel in dangerous:
            self.assertNotIn(rel, published_paths, rel)
        self.assertNotIn(".gitignore", published_paths)
        self.assertFalse((self.output / ".gitignore").exists())

        # Original dangerous files remain untouched in source; script is non-destructive.
        for rel in dangerous:
            self.assertTrue((self.source / rel).exists(), rel)

    def test_files_with_high_confidence_secrets_are_not_copied_or_printed(self):
        github_token = "ghp_" + ("A" * 30)
        private_key = (
            "-----BEGIN OPENSSH PRIVATE " + "KEY-----\n"
            + "abc\n" + "-----END OPENSSH PRIVATE " + "KEY-----"
        )
        api_key = "api" + "_key = '" + "ABCDEFG12345678" + "'"
        password_value = ("pass" + "word" + ": '" + "SuperSecret123" + "'")
        aws_key = "AKIA" + ("A" * 16)
        safe = self._write("notes.txt", "safe")
        self._write("doc1.txt", github_token)
        self._write("doc2.txt", private_key)
        self._write("doc3.txt", api_key)
        self._write("doc4.txt", password_value)
        self._write("doc5.txt", aws_key)

        report = prepare_github(self.source, self.output)
        self.assertTrue((self.output / "notes.txt").exists())
        self.assertNotIn("notes.txt", [p for p, _, _ in report.secret_hits])

        published_text = "\n".join(
            p.read_text(encoding="utf-8", errors="replace")
            for p in self.output.rglob("*") if p.is_file() and p.suffix in {".txt", ".md", ".py"}
        )
        for secret in (github_token, private_key, "ABCDEFG12345678", "SuperSecret123", aws_key):
            self.assertNotIn(secret, published_text)

        # Nothing matching secret content was copied; report only names + pattern + line, not value.
        self.assertTrue(report.secret_hits)
        rendered_report = repr(report)
        for secret in (github_token, private_key, "ABCDEFG12345678", "SuperSecret123", aws_key):
            self.assertNotIn(secret, rendered_report)
        self.assertTrue(any(p.startswith("doc") for p, _, _ in report.secret_hits))
        self.assertTrue(safe.exists())

    def test_skips_symlinks_and_rejects_in_place_or_nested_output(self):
        self._write("main.py", "x")
        outside = self.tmp / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("x", encoding="utf-8")
        try:
            (self.source / "linked").symlink_to(outside, target_is_directory=True)
            (self.source / "linked.txt").symlink_to(outside / "secret.txt")
        except OSError:
            self.skipTest("Symlinks are not available on this system")

        report = prepare_github(self.source, self.output)
        self.assertFalse((self.output / "linked").exists())
        self.assertFalse((self.output / "linked.txt").exists())
        self.assertTrue(report.skipped_symlinks)

        with self.assertRaises(ValueError):
            prepare_github(self.source, self.source)
        with self.assertRaises(ValueError):
            prepare_github(self.source, self.source / "GitHub")
        with self.assertRaises(ValueError):
            prepare_github(self.source, self.tmp)

        # A separate output inside source is supported only under source/export/.
        in_source_output = self.source / "export" / self.source.name
        prepare_github(self.source, in_source_output)
        self.assertTrue((in_source_output / "main.py").is_file())
        self.assertTrue((in_source_output / "main.py").is_file())

    def test_copies_only_project_sounds_and_removes_user_added_sounds(self):
        self._write("sounds/koala_default.wav", b"RIFF project")
        self._write("sounds/Sound_01.wav", b"RIFF project")
        self._write("sounds/Sound_13.wav", b"RIFF project")
        self._write("sounds/my_voice.wav", b"RIFF user")
        self._write("sounds/Sound_14.wav", b"RIFF user")
        self._write("sounds/notes.txt", "user note")
        self._write("sounds/nested/Sound_01.wav", b"RIFF user")

        report = prepare_github(self.source, self.output)

        for rel in ("sounds/koala_default.wav", "sounds/Sound_01.wav", "sounds/Sound_13.wav"):
            self.assertTrue((self.output / rel).is_file(), rel)
        for rel in ("sounds/my_voice.wav", "sounds/Sound_14.wav", "sounds/notes.txt", "sounds/nested/Sound_01.wav"):
            self.assertFalse((self.output / rel).exists(), rel)
            self.assertIn(rel, report.skipped_dangerous)

    def test_skips_windows_directory_junctions(self):
        if os.name != "nt":
            self.skipTest("Windows directory junctions")
        self._write("main.py", "x")
        outside = self.tmp / "outside"
        outside.mkdir()
        (outside / "notes.txt").write_text("safe", encoding="utf-8")
        linked = self.source / "linked"
        created = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(linked), str(outside)],
            capture_output=True,
            check=False,
        )
        if created.returncode != 0:
            self.skipTest("Could not create Windows directory junction")
        self.addCleanup(lambda: linked.rmdir() if os.path.isjunction(linked) else None)

        report = prepare_github(self.source, self.output)

        self.assertFalse((self.output / "linked").exists())
        self.assertFalse((self.output / "linked" / "notes.txt").exists())
        self.assertIn("linked/", report.skipped_symlinks)
        self.assertNotIn("linked/notes.txt", report.copied)
        self.assertNotIn("linked/notes.txt", report.skipped_dangerous)
        self.assertTrue((outside / "notes.txt").exists())

    def test_main_default_output_is_export_with_original_folder_name(self):
        import tools.prepare_github as pg

        source_root = self.tmp / "Koala Time"
        source_root.mkdir()
        (source_root / "tools").mkdir()
        fake_module_file = source_root / "tools" / "prepare_github.py"
        fake_module_file.write_text("# test", encoding="utf-8")

        with patch.object(pg, "__file__", str(fake_module_file)), \
                patch.object(pg, "prepare_github", return_value=pg.Report()) as run, \
                patch.object(pg, "print_report"):
            self.assertEqual(pg.main([]), 0)

        called_source, called_output = run.call_args.args
        expected_output = source_root.resolve() / "export" / source_root.name
        self.assertEqual(called_source, source_root.resolve())
        self.assertEqual(called_output, expected_output)
        self.assertEqual(called_output.name, called_source.name)
        self.assertEqual(called_output.parent.name, "export")
        self.assertEqual(called_output.parent.parent, called_source)

    def test_output_must_not_overwrite_without_force_and_force_only_removes_output(self):
        self._write("main.py", "x")
        self.output.mkdir()
        marker = self.output / "old.txt"
        marker.write_text("old", encoding="utf-8")

        with self.assertRaises(FileExistsError):
            prepare_github(self.source, self.output)
        self.assertTrue(marker.exists())

        prepare_github(self.source, self.output, force=True)
        self.assertFalse(marker.exists())
        self.assertTrue((self.output / "main.py").exists())
        self.assertTrue((self.source / "main.py").exists())

    def test_unknown_or_too_large_content_is_not_published(self):
        self._write("safe.py", "x")
        self._write("unknown.bin", b"\x00\x01\x02\x03")
        self._write("huge.txt", "x" * 10)
        import tools.prepare_github as pg
        old_limit = pg.MAX_SCAN_BYTES
        pg.MAX_SCAN_BYTES = 5
        self.addCleanup(setattr, pg, "MAX_SCAN_BYTES", old_limit)
        report = prepare_github(self.source, self.output)
        self.assertTrue((self.output / "safe.py").exists())
        self.assertFalse((self.output / "unknown.bin").exists())
        self.assertFalse((self.output / "huge.txt").exists())
        self.assertIn("huge.txt", report.too_large)


if __name__ == "__main__":
    unittest.main()

