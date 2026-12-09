"""Контрактные проверки хранилища в полностью изолированном KOALA_HOME."""
import copy
import glob
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import paths
from app.models import Alarm
from app.storage import AlarmsStore, ConfigStore, parse_alarms


class StorageContractTests(unittest.TestCase):
    def setUp(self):
        self._home = tempfile.TemporaryDirectory(prefix="koala_test_storage_")
        self.addCleanup(self._home.cleanup)
        env = patch.dict(os.environ, {"KOALA_HOME": self._home.name})
        env.start()
        self.addCleanup(env.stop)
        paths.ensure_dirs()
        self.alarms_path = paths.alarms_json()
        self.backups_dir = paths.backups_dir()

    def _write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def _write_json(self, path, data):
        self._write(path, json.dumps(data, ensure_ascii=False))

    @staticmethod
    def _alarm_raw(alarm_id="a", name="Alarm"):
        return {"id": alarm_id, "name": name, "type": "daily", "time": "09:00"}

    def _new_alarms_store(self):
        return AlarmsStore(self.alarms_path, self.backups_dir)

    def _quarantined(self, path=None):
        return glob.glob((path or self.alarms_path) + ".corrupt-*")

    def test_valid_dict_with_alarms_list_loads(self):
        raw = (
            '{"version": 1, "alarms": ['
            '{"id": "valid-alarm", "name": "Valid", "type": "daily", "time": "09:00"}]}'
        )
        self._write(self.alarms_path, raw)
        store = self._new_alarms_store()
        store.load()

        self.assertIsNone(store.last_recovery)
        self.assertEqual(len(store.alarms), 1)
        self.assertEqual(store.alarms[0].id, "valid-alarm")
        self.assertEqual(store.alarms[0].name, "Valid")
        self.assertEqual(self._quarantined(), [])
        with open(self.alarms_path, "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), raw)

    def test_bare_list_is_quarantined_not_accepted_as_empty_success(self):
        raw = '[{"id": "legacy", "name": "Legacy", "time": "09:00"}]'
        self._write(self.alarms_path, raw)
        store = self._new_alarms_store()
        store.load()

        self.assertEqual(store.alarms, [])
        self.assertEqual(store.last_recovery, "empty")
        self.assertFalse(os.path.exists(self.alarms_path))
        quarantined = self._quarantined()
        self.assertEqual(len(quarantined), 1)
        with open(quarantined[0], "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), raw)

    def test_null_alarms_is_quarantined_not_accepted_as_empty_success(self):
        raw = '{"version": 1, "alarms": null}'
        self._write(self.alarms_path, raw)
        store = self._new_alarms_store()
        store.load()

        self.assertEqual(store.alarms, [])
        self.assertEqual(store.last_recovery, "empty")
        self.assertFalse(os.path.exists(self.alarms_path))
        quarantined = self._quarantined()
        self.assertEqual(len(quarantined), 1)
        with open(quarantined[0], "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), raw)

    def test_oserror_does_not_quarantine_or_overwrite(self):
        raw = '{"version": 1, "alarms": [{"id": "kept", "name": "Kept"}]}'
        self._write(self.alarms_path, raw)
        store = self._new_alarms_store()

        with patch.object(store._store, "_read", side_effect=OSError("read denied")):
            with self.assertRaises(OSError):
                store.load()

        self.assertTrue(os.path.exists(self.alarms_path))
        with open(self.alarms_path, "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), raw)
        self.assertEqual(self._quarantined(), [])
        self.assertFalse(os.path.exists(self.alarms_path + ".tmp"))
        self.assertFalse(os.path.exists(self.alarms_path + ".bak"))

    def test_missing_main_with_corrupt_backup_is_recovery_failure(self):
        backup = self.alarms_path + ".bak"
        raw = "{broken backup"
        self._write(backup, raw)
        store = self._new_alarms_store()

        store.load()

        self.assertEqual(store.alarms, [])
        self.assertEqual(store.last_recovery, "empty")
        self.assertFalse(os.path.exists(self.alarms_path))
        self.assertFalse(os.path.exists(backup))
        quarantined = self._quarantined(backup)
        self.assertEqual(len(quarantined), 1)
        with open(quarantined[0], "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), raw)

    def test_config_records_recovery_status(self):
        settings_path = paths.settings_json()
        raw = "{broken settings"
        self._write(settings_path, raw)

        config = ConfigStore(settings_path)

        self.assertEqual(config.last_recovery, "corrupt")
        self.assertIs(config.get("silent_mode"), False)
        self.assertFalse(os.path.exists(settings_path + ".tmp"))
        quarantined = self._quarantined(settings_path)
        self.assertEqual(len(quarantined), 1)
        with open(quarantined[0], "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), raw)

    def test_failed_settings_write_keeps_previous_memory_state(self):
        settings_path = paths.settings_json()
        config = ConfigStore(settings_path)
        before = config.as_dict()

        with patch.object(config._store, "save", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                config.set_many({"silent_mode": True, "autostart": True})

        self.assertEqual(config.as_dict(), before)

    def test_start_hidden_is_not_migrated_or_rewritten(self):
        raw = '{"version": 1, "start_hidden": true, "autostart": false}'
        settings_path = paths.settings_json()
        self._write(settings_path, raw)

        config = ConfigStore(settings_path)

        self.assertNotIn("start_hidden", config.as_dict())
        self.assertIsNone(config.get("start_hidden"))
        self.assertIs(config.get("start_to_tray"), False)
        self.assertIs(config.get("autostart"), False)
        with open(settings_path, "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), raw)
        self.assertFalse(os.path.exists(settings_path + ".tmp"))

    def test_invalid_alarm_structure_uses_valid_backup(self):
        backup = self.alarms_path + ".bak"
        saved = {"version": 1, "alarms": [self._alarm_raw("a", "A"),
                                          self._alarm_raw("b", "B")]}
        self._write_json(backup, saved)
        self._write(self.alarms_path, "[]")

        store = self._new_alarms_store()
        store.load()

        self.assertEqual([a.name for a in store.alarms], ["A", "B"])
        self.assertEqual(store.last_recovery, "bak")
        self.assertFalse(os.path.exists(self.alarms_path))
        self.assertEqual(len(self._quarantined()), 1)
        with open(backup, "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f), saved)

    def test_partial_alarm_corruption_uses_backup_and_preserves_it(self):
        backup = self.alarms_path + ".bak"
        saved = {"version": 1, "alarms": [self._alarm_raw("a", "A"),
                                          self._alarm_raw("b", "B")]}
        self._write_json(backup, saved)
        self._write_json(self.alarms_path,
                         {"version": 1, "alarms": [self._alarm_raw("a", "A"), 7]})

        store = self._new_alarms_store()
        store.load()
        self.assertEqual([a.name for a in store.alarms], ["A", "B"])
        self.assertEqual(store.last_recovery, "bak")
        store.save()

        with open(backup, "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f), saved)
        with open(self.alarms_path, "r", encoding="utf-8") as f:
            self.assertEqual([a["name"] for a in json.load(f)["alarms"]], ["A", "B"])

    def test_partial_alarm_corruption_without_backup_is_reported(self):
        self._write_json(self.alarms_path,
                         {"version": 1, "alarms": [self._alarm_raw("a", "A"), None]})
        store = self._new_alarms_store()
        store.load()

        self.assertEqual(store.alarms, [])
        self.assertEqual(store.last_recovery, "empty")
        self.assertFalse(os.path.exists(self.alarms_path))
        self.assertEqual(len(self._quarantined()), 1)

    def test_duplicate_alarm_ids_are_rejected(self):
        duplicate = self._alarm_raw("same", "Duplicate")
        with self.assertRaises(ValueError):
            parse_alarms({"version": 1, "alarms": [duplicate, duplicate]})

        self._write_json(self.alarms_path,
                         {"version": 1, "alarms": [duplicate, duplicate]})
        store = self._new_alarms_store()
        store.load()
        self.assertEqual(store.alarms, [])
        self.assertEqual(store.last_recovery, "empty")

        store = self._new_alarms_store()
        store.load()
        original = Alarm(id="same", name="Original")
        store.add(original)
        with self.assertRaises(ValueError):
            store.add(Alarm(id="same", name="Other"))
        self.assertEqual(len(store.alarms), 1)

    def test_failed_alarm_mutations_keep_memory_and_disk_unchanged(self):
        store = self._new_alarms_store()
        store.load()
        original = Alarm(id="original", name="Original")
        store.add(original)
        before = copy.deepcopy(store.alarms)
        with open(self.alarms_path, "r", encoding="utf-8") as f:
            disk_before = f.read()

        candidate = copy.deepcopy(original)
        candidate.name = "Changed"
        with patch.object(store._store, "save", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                store.add(Alarm(id="new", name="New"))
            self.assertEqual(store.alarms, before)
            with self.assertRaises(OSError):
                store.update(candidate)
            self.assertEqual(store.alarms, before)
            with self.assertRaises(OSError):
                store.remove(original.id)
            self.assertEqual(store.alarms, before)
            with self.assertRaises(OSError):
                store.replace_all([])
            self.assertEqual(store.alarms, before)

        with open(self.alarms_path, "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), disk_before)

    def test_invalid_current_file_does_not_replace_good_backup(self):
        store = self._new_alarms_store()
        store.load()
        store.add(Alarm(id="a", name="A"))
        store.add(Alarm(id="b", name="B"))
        with open(self.alarms_path + ".bak", "r", encoding="utf-8") as f:
            backup_names = [a["name"] for a in json.load(f)["alarms"]]
        self.assertEqual(backup_names, ["A"])

        self._write_json(self.alarms_path,
                         {"version": 1, "alarms": [self._alarm_raw("a", "A"), 3]})
        store.save()

        with open(self.alarms_path + ".bak", "r", encoding="utf-8") as f:
            self.assertEqual([a["name"] for a in json.load(f)["alarms"]], ["A"])
        with open(self.alarms_path, "r", encoding="utf-8") as f:
            self.assertEqual([a["name"] for a in json.load(f)["alarms"]], ["A", "B"])

    def test_unreadable_current_file_blocks_save_without_overwrite(self):
        store = self._new_alarms_store()
        store.load()
        store.add(Alarm(id="a", name="A"))
        store.add(Alarm(id="b", name="B"))
        with open(self.alarms_path, "rb") as f:
            main_before = f.read()
        with open(self.alarms_path + ".bak", "rb") as f:
            backup_before = f.read()
        memory_before = copy.deepcopy(store.alarms)

        with patch.object(store._store, "_validated", side_effect=OSError("read denied")):
            with self.assertRaises(OSError):
                store.save()

        with open(self.alarms_path, "rb") as f:
            self.assertEqual(f.read(), main_before)
        with open(self.alarms_path + ".bak", "rb") as f:
            self.assertEqual(f.read(), backup_before)
        self.assertEqual(store.alarms, memory_before)
        self.assertFalse(os.path.exists(self.alarms_path + ".tmp"))

    def test_failed_backup_copy_preserves_existing_backup(self):
        store = self._new_alarms_store()
        store.load()
        store.add(Alarm(id="a", name="A"))
        store.add(Alarm(id="b", name="B"))
        with open(self.alarms_path, "rb") as f:
            main_before = f.read()
        with open(self.alarms_path + ".bak", "rb") as f:
            backup_before = f.read()

        def partial_copy(_source, destination):
            with open(destination, "wb") as f:
                f.write(b"{partial")
            raise OSError("backup disk full")

        with patch("app.storage.shutil.copy2", side_effect=partial_copy):
            with self.assertRaises(OSError):
                store.save()

        with open(self.alarms_path, "rb") as f:
            self.assertEqual(f.read(), main_before)
        with open(self.alarms_path + ".bak", "rb") as f:
            self.assertEqual(f.read(), backup_before)
        self.assertFalse(os.path.exists(self.alarms_path + ".bak.tmp"))
        self.assertFalse(os.path.exists(self.alarms_path + ".tmp"))

    def test_invalid_config_structure_uses_valid_backup(self):
        settings_path = paths.settings_json()
        self._write_json(settings_path + ".bak", {"language": "en", "silent_mode": True})
        self._write(settings_path, "[]")

        config = ConfigStore(settings_path)

        self.assertEqual(config.get("language"), "en")
        self.assertIs(config.get("silent_mode"), True)
        self.assertEqual(config.last_recovery, "bak")
        self.assertEqual(len(self._quarantined(settings_path)), 1)

    def test_infinite_grace_value_falls_back_to_default(self):
        settings_path = paths.settings_json()
        self._write(settings_path, '{"missed_grace_minutes": 1e999}')

        config = ConfigStore(settings_path)

        self.assertEqual(config.get("missed_grace_minutes"), 15)


if __name__ == "__main__":
    unittest.main()
