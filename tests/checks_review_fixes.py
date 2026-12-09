"""Регрессии по полному ревью проекта."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel

from app import i18n
from app.engine import AlarmEngine
from app.models import Alarm
from app.scheduler import alarms_conflict, humanize_next
from app.storage import ConfigStore, SCHEMA_VERSION, parse_alarms
from app.ui.ring_window import RingWindow
from app.ui.theme import QSS
from app.ui.widgets import AlarmCard


class ReviewFixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt_app = QApplication.instance() or QApplication([])

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="koala_review_")
        self.addCleanup(self._tmp.cleanup)
        self._old_language = i18n.language()
        self.addCleanup(i18n.set_language, self._old_language)

    # ---------- E01-E03: scheduling / conflicts ----------

    def test_disabled_source_does_not_emit_due_snooze(self):
        class Store:
            def __init__(self):
                self.alarm = Alarm(id="a", name="Test", type="daily", time="23:59", enabled=True)
                self.alarms = [self.alarm]

            def get(self, alarm_id):
                return self.alarm if alarm_id == self.alarm.id else None

            def save(self):
                pass

        store = Store()
        config = type("Config", (), {"get": lambda _self, key, default=None: default})()
        engine = AlarmEngine(store, config)
        engine.snooze([{"alarm_id": "a", "name": "Test"}], 1)
        engine._snoozes[0]["when"] = datetime.now() - timedelta(seconds=1)
        store.alarm.enabled = False
        fired = []
        engine.fireGroup.connect(fired.append)
        engine._tick()
        self.assertEqual(fired, [])

    def test_disabling_main_window_alarm_cancels_only_its_snoozes(self):
        from app.sound import SoundEngine
        from app.storage import AlarmsStore
        from app.ui.main_window import MainWindow

        alarms = AlarmsStore(str(Path(self._tmp.name) / "alarms.json"), str(Path(self._tmp.name) / "backups"))
        alarms.load()
        source_a = Alarm(id="a", name="A", type="daily", time="23:59")
        source_b = Alarm(id="b", name="B", type="daily", time="23:59")
        alarms.add(source_a)
        alarms.add(source_b)
        config = ConfigStore(str(Path(self._tmp.name) / "config.json"))
        engine = AlarmEngine(alarms, config)
        sound = SoundEngine()
        window = MainWindow(alarms, config, engine, sound)
        self.addCleanup(window.deleteLater)
        self.addCleanup(sound.stop_all)
        engine.snooze([{"alarm_id": "a"}, {"alarm_id": "b"}], 5)
        window._on_toggle("a", False)
        self.assertEqual({task["alarm_id"] for task in engine._snoozes}, {"b"})

    def test_removing_alarm_from_ring_keeps_other_alarms(self):
        # Ring-level check: only matching alarm_id is removed; other alarms survive.
        entries = [
            {"alarm_id": "a", "name": "A", "when": datetime.now()},
            {"alarm_id": "b", "name": "B", "when": datetime.now()},
        ]
        ring = RingWindow(entries, silent=True)
        self.addCleanup(ring.deleteLater)
        self.assertTrue(ring.contains_alarm("a"))
        self.assertTrue(ring.remove_alarm("a"))
        self.assertEqual(ring.alarm_ids(), {"b"})
        rendered = "\n".join(w.text() for w in ring._entry_widgets)
        self.assertNotIn("   A", rendered)
        self.assertIn("   B", rendered)

    def test_removing_alarm_stops_notify_only_sound(self):
        from app.sound import SoundEngine
        from app.storage import AlarmsStore
        from app.ui.main_window import MainWindow

        alarms = AlarmsStore(str(Path(self._tmp.name) / "notify-alarms.json"), str(Path(self._tmp.name) / "backups"))
        alarms.load()
        config = ConfigStore(str(Path(self._tmp.name) / "notify-config.json"))
        sound = SoundEngine()
        window = MainWindow(alarms, config, AlarmEngine(alarms, config), sound)
        self.addCleanup(window.deleteLater)
        self.addCleanup(sound.stop_all)
        window._sound.play = lambda *args, **kwargs: True
        stopped = []
        window._sound.stop = stopped.append
        window._notify_sounds["a"] = ["notify:1"]
        window._remove_alarm_from_rings("a")
        self.assertEqual(stopped, ["notify:1"])
        self.assertNotIn("a", window._notify_sounds)

    def test_main_window_removing_alarm_keeps_other_grouped_sound_and_entries(self):
        from app.sound import SoundEngine
        from app.storage import AlarmsStore
        from app.ui.main_window import MainWindow

        class FakeRing:
            def __init__(self, entries, on_close):
                self.entries_data = list(entries)
                self.on_close = on_close

            def alarm_ids(self):
                return {e["alarm_id"] for e in self.entries_data}

            def contains_alarm(self, alarm_id):
                return alarm_id in self.alarm_ids()

            def remove_alarm(self, alarm_id):
                self.entries_data = [e for e in self.entries_data if e["alarm_id"] != alarm_id]
                return True

            def entries(self):
                return list(self.entries_data)

            def is_empty(self):
                return not self.entries_data

            def set_silent(self, value):
                self.silent = value

            def set_sound_error(self, value):
                self.sound_error = value

            def close(self):
                self.on_close()

            # Sound restart only needs entries; no Qt ring teardown in this logic test.

        alarms = AlarmsStore(str(Path(self._tmp.name) / "group-alarms.json"), str(Path(self._tmp.name) / "backups"))
        alarms.load()
        config = ConfigStore(str(Path(self._tmp.name) / "group-config.json"))
        sound = SoundEngine()
        window = MainWindow(alarms, config, AlarmEngine(alarms, config), sound)
        self.addCleanup(window.deleteLater)
        self.addCleanup(sound.stop_all)
        ring = FakeRing([
            {"alarm_id": "a", "name": "A", "sound": "a.wav", "volume": 50},
            {"alarm_id": "b", "name": "B", "sound": "b.wav", "volume": 80},
        ], lambda: window._on_ring_closed("ring:test"))
        window._rings["ring:test"] = ring
        played = []
        stopped = []
        window._sound.stop = stopped.append
        window._sound.play = lambda *args, **kwargs: played.append(args) or True
        window._remove_alarm_from_rings("a")
        self.assertIn("ring:test", window._rings)
        self.assertEqual(ring.alarm_ids(), {"b"})
        self.assertTrue(stopped)
        self.assertTrue(played)
        self.assertEqual(played[-1][1], "b.wav")
        window._remove_alarm_from_rings("b")
        self.assertNotIn("ring:test", window._rings)

    def test_completed_and_missed_once_do_not_conflict(self):
        recurring = Alarm(type="daily", time="09:00", enabled=True)
        once = Alarm(type="once", time="09:00", date="2026-12-07",
                     status="active", enabled=True)
        self.assertTrue(alarms_conflict(once, recurring))
        once.status = "done"
        self.assertFalse(alarms_conflict(once, recurring))
        once.status = "missed"
        self.assertFalse(alarms_conflict(once, recurring))
        once2 = Alarm(type="once", time="09:00", date="2026-12-07",
                      status="done", enabled=True)
        self.assertFalse(alarms_conflict(once, once2))

    # ---------- E04: quarantine ----------

    def test_quarantine_does_not_overwrite_existing_quarantine(self):
        root = Path(self._tmp.name)
        p = root / "alarms.json"
        p.write_text("new corrupt", encoding="utf-8")
        target = Path(str(p) + ".corrupt-100")
        target.write_text("old quarantined", encoding="utf-8")
        from app.storage import JsonStore
        json_store = JsonStore(str(p))
        with patch("app.storage.time.time", return_value=100):
            json_store._quarantine(str(p))
        self.assertEqual(target.read_text(encoding="utf-8"), "old quarantined")
        rescued = Path(str(p) + ".corrupt-100-1")
        self.assertTrue(rescued.exists())
        self.assertEqual(rescued.read_text(encoding="utf-8"), "new corrupt")
        self.assertFalse(p.exists())

    # ---------- E05-E08: schema / numeric validation ----------

    def test_days_reject_truncation_and_boolean_values_by_ignoring_invalid_entries(self):
        alarm = Alarm.from_dict({"days": [0.5, 1.5, 6.9, True, False, 1.0, 6.0, -0.5, 0, 1, 6, 6]})
        self.assertEqual(alarm.days, [0, 1, 6])
        # Verify that no fractional value was truncated into an extra weekday.
        alarm_fraction = Alarm.from_dict({"days": [0.5, 1.5, 6.9, -0.5]})
        self.assertEqual(alarm_fraction.days, [])

    def test_fractional_volume_is_not_truncated(self):
        for bad in (1.5, 99.9, "1.5", True, False, float("nan"), float("inf"), None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    Alarm.from_dict({"volume": bad})
        self.assertEqual(Alarm.from_dict({"volume": 1}).volume, 1)
        self.assertEqual(Alarm.from_dict({"volume": 100}).volume, 100)
        self.assertEqual(Alarm.from_dict({"volume": "70"}).volume, 70)
        self.assertEqual(Alarm.from_dict({"volume": 0}).volume, 1)
        self.assertEqual(Alarm.from_dict({"volume": 101}).volume, 100)

    def test_missed_grace_requires_integer_and_does_not_truncate(self):
        normalize = ConfigStore._normalize
        self.assertEqual(normalize("missed_grace_minutes", 1), 1)
        self.assertEqual(normalize("missed_grace_minutes", 720), 720)
        for bad in (1.5, 1.9, True, False, float("inf"), float("nan")):
            with self.subTest(bad=bad):
                self.assertEqual(normalize("missed_grace_minutes", bad), 15)
        self.assertEqual(normalize("missed_grace_minutes", 1.0), 1)

    def test_boolean_normalization_rejects_arbitrary_strings(self):
        normalize = ConfigStore._normalize
        for key in ("silent_mode", "autostart", "start_to_tray"):
            self.assertIs(normalize(key, True), True)
            self.assertIs(normalize(key, False), False)
            self.assertIs(normalize(key, "false"), False)
            self.assertIs(normalize(key, "true"), True)
            self.assertIs(normalize(key, "definitely-not-a-bool"), False)

    def test_name_length_matches_reload(self):
        from app.ui.alarm_dialog import AlarmDialog
        dialog = AlarmDialog(sound=None, alarms=[])
        self.addCleanup(dialog.deleteLater)
        self.assertEqual(dialog.name_edit.maxLength(), 100)
        dialog.name_edit.setText("X" * 150)
        alarm = Alarm(id="a", name="Old", type="daily", time="09:00")
        dialog._write_into(alarm, fresh_once=False)
        self.assertEqual(len(alarm.name), 100)

    def test_config_rejects_unknown_keys_and_sanitizes_known_keys(self):
        path = Path(self._tmp.name) / "settings" / "config.json"
        config = ConfigStore(str(path))
        with self.assertRaises(ValueError):
            config.set("invented_key", "x")
        with self.assertRaises(ValueError):
            config.set_many({"invented_key": "x"})
        config.set("missed_grace_minutes", 5)
        on_disk = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(set(on_disk), set(ConfigStore._parse({})))
        self.assertNotIn("invented_key", on_disk)

    def test_version_must_be_current_integer(self):
        with self.assertRaises(ValueError):
            ConfigStore._parse({"version": "garbage"})
        with self.assertRaises(ValueError):
            ConfigStore._parse({"version": SCHEMA_VERSION + 1})
        with self.assertRaises(ValueError):
            ConfigStore._parse({"version": True})
        with self.assertRaises(ValueError):
            parse_alarms({"version": "garbage", "alarms": []})
        with self.assertRaises(ValueError):
            parse_alarms({"version": SCHEMA_VERSION + 1, "alarms": []})
        self.assertEqual(parse_alarms({"alarms": []}), [])

    # ---------- E09-E11 / key integrity ----------

    def test_once_current_minute_is_checked_against_actual_seconds(self):
        from PySide6.QtCore import QDate, QTime
        from PySide6.QtWidgets import QMessageBox
        from app.ui.alarm_dialog import AlarmDialog

        class FrozenDateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2026, 12, 7, 12, 0, 30)

        dialog = AlarmDialog(sound=None, alarms=[])
        self.addCleanup(dialog.deleteLater)
        dialog.type_combo.setCurrentIndex(dialog.type_combo.findData("once"))
        dialog.date_edit.setDate(QDate(2026, 12, 7))
        dialog.time_edit.setTime(QTime(12, 0))
        dialog._check_duplicate = lambda: True
        with patch("app.ui.alarm_dialog.datetime", FrozenDateTime), \
                patch("app.ui.alarm_dialog.QMessageBox.question", return_value=QMessageBox.StandardButton.No) as question:
            dialog._on_save()
        question.assert_called_once()

    def test_quit_stops_all_sound(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / "main.py").read_text(encoding="utf-8")
        on_quit = source.split("def _on_quit()", 1)[1].split("app.aboutToQuit", 1)[0]
        self.assertIn("sound.stop_all()", on_quit)
        self.assertIn("engine.stop()", on_quit)
        self.assertIn("engine.flush()", on_quit)

    def test_qss_meta_label_is_connected(self):
        self.assertIn("QLabel#metaLabel", QSS)
        source = Path(__file__).resolve().parents[1] / "app" / "ui" / "widgets.py"
        text = source.read_text(encoding="utf-8")
        self.assertIn('setObjectName("metaLabel")', text)
        card = AlarmCard(Alarm(name="Test", type="daily", time="09:00"))
        self.addCleanup(card.deleteLater)
        self.assertEqual(card.meta_label.objectName(), "metaLabel")

    def test_i18n_ru_en_and_placeholders_match_and_no_orphans_from_review_remain(self):
        import string

        def placeholders(text):
            return sorted({
                field_name.split(".")[0].split("[")[0]
                for _literal, field_name, _format_spec, _conversion
                in string.Formatter().parse(text)
                if field_name is not None
            })

        self.assertEqual(set(i18n.RU), set(i18n.EN))
        for key in i18n.RU:
            self.assertEqual(placeholders(i18n.RU[key]), placeholders(i18n.EN[key]), key)
        for key in (
            "alarm.error.bad_volume", "name.quoted", "name.value", "names.separator",
            "log.firing.item", "log.sound_invalid_path", "log.instance_lock_not_held",
            "alarmdlg.sounds_empty", "date.short", "date.edit",
        ):
            self.assertIn(key, i18n.RU)
            self.assertIn(key, i18n.EN)
        self.assertNotIn("notify.sound_error", i18n.RU)
        self.assertNotIn("notify.sound_error", i18n.EN)
        self.assertNotIn("log.alarm_skipped", i18n.RU)
        self.assertNotIn("log.alarm_skipped", i18n.EN)

    def test_language_sensitive_names_and_dates(self):
        i18n.set_language("en")
        self.assertEqual(i18n.t("name.quoted", name="Test"), "“Test”")
        self.assertEqual(i18n.t("names.separator").join(["A", "B"]), "A, B")
        self.assertEqual(i18n.t("name.value", name="A", value="B"), "“A” — B")
        self.assertEqual(i18n.t("log.firing.item", name="A", time="09:00"), "“A” (09:00)")
        i18n.set_language("ru")
        self.assertEqual(i18n.t("name.quoted", name="Test"), "«Test»")
        self.assertEqual(i18n.t("log.firing.item", name="A", time="09:00"), "«A» (09:00)")

    def test_main_window_card_cache_is_reused(self):
        source = Path(__file__).resolve().parents[1] / "app" / "ui" / "main_window.py"
        text = source.read_text(encoding="utf-8")
        self.assertIn("return self._cards.get(alarm_id)", text)
        self.assertIn("self._cards[alarm.id] = card", text)
        self.assertIn("self._cards.pop(w.alarm_id(), None)", text)

    def test_rebuild_computes_next_trigger_once_per_alarm(self):
        from app.sound import SoundEngine
        from app.storage import AlarmsStore
        from app.ui.main_window import MainWindow
        import app.ui.main_window as main_window_module

        alarms = AlarmsStore(str(Path(self._tmp.name) / "cache-alarms.json"), str(Path(self._tmp.name) / "backups"))
        alarms.load()
        alarms.add(Alarm(id="a", name="A", type="daily", time="09:00"))
        alarms.add(Alarm(id="b", name="B", type="daily", time="10:00"))
        config = ConfigStore(str(Path(self._tmp.name) / "cache-config.json"))
        sound = SoundEngine()
        window = MainWindow(alarms, config, AlarmEngine(alarms, config), sound)
        self.addCleanup(window.deleteLater)
        self.addCleanup(sound.stop_all)
        original = main_window_module.scheduler.next_trigger
        with patch.object(main_window_module.scheduler, "next_trigger", side_effect=original) as next_trigger:
            window.rebuild()
        self.assertEqual(next_trigger.call_count, len(alarms.alarms))

    def test_card_accepts_precomputed_next_when_without_recalculation(self):
        card = AlarmCard(Alarm(name="Test", type="daily", time="09:00"))
        self.addCleanup(card.deleteLater)
        with patch("app.ui.widgets.next_trigger") as next_trigger:
            card.refresh(card._alarm, datetime.now(), next_when=None)
        next_trigger.assert_not_called()


if __name__ == "__main__":
    unittest.main()
