"""Настройки приложения: вкладки «Общие», «Звуки», «Поведение будильников», «Сервис»."""
import copy
import json

from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog,
                               QGridLayout, QGroupBox, QHBoxLayout, QLabel,
                               QMessageBox, QPushButton, QSpinBox, QTabWidget,
                               QVBoxLayout, QWidget)

from .. import paths, system
from ..i18n import languages, plural_alarm, t
from ..logger import get_logger
from ..storage import DEFAULT_CONFIG, ConfigStore, parse_alarms
from .theme import app_icon

log = get_logger()


class SettingsDialog(QDialog):
    def __init__(self, config, alarms, mainwin, parent=None):
        super().__init__(parent)
        self._config = config
        self._alarms = alarms
        self._mainwin = mainwin
        # сервисные операции (сброс/импорт) применяются сразу ради обратной связи,
        # но при «Отмена» должны откатываться — храним функции отката в обратном порядке
        self._undo_stack = []

        self.setWindowTitle(t("settings.title"))
        self.setWindowIcon(app_icon())
        self.setMinimumWidth(520)
        self.setModal(True)

        root = QVBoxLayout(self)
        tabs = QTabWidget()
        root.addWidget(tabs)

        tabs.addTab(self._tab_general(), t("settings.tab.general"))
        tabs.addTab(self._tab_sounds(), t("settings.tab.sounds"))
        tabs.addTab(self._tab_behavior(), t("settings.tab.behavior"))
        tabs.addTab(self._tab_service(), t("settings.tab.service"))

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton(t("common.cancel"))
        cancel.clicked.connect(self.reject)
        ok = QPushButton(t("common.save"))
        ok.setObjectName("primaryButton")
        ok.clicked.connect(self._apply)
        buttons.addWidget(cancel)
        buttons.addWidget(ok)
        root.addLayout(buttons)

        self._load_values()

    # ---------- вкладка «Общие» ----------

    def _tab_general(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        self.silent_check = QCheckBox(t("settings.silent"))
        lay.addWidget(self.silent_check)

        lang_group = QGroupBox(t("settings.language_group"))
        lang_lay = QVBoxLayout(lang_group)
        self.lang_combo = QComboBox()
        for code in languages():
            self.lang_combo.addItem(t(f"language.{code}"), code)
        lang_hint = QLabel(t("settings.language.hint"))
        lang_hint.setObjectName("noteLabel")
        lang_hint.setWordWrap(True)
        lang_lay.addWidget(self.lang_combo)
        lang_lay.addWidget(lang_hint)
        lay.addWidget(lang_group)

        group = QGroupBox(t("settings.close_group"))
        g = QVBoxLayout(group)
        self.close_combo = QComboBox()
        self.close_combo.addItem(t("settings.close.tray"), "tray")
        self.close_combo.addItem(t("settings.close.exit"), "exit")
        g.addWidget(self.close_combo)
        lay.addWidget(group)

        group2 = QGroupBox(t("settings.start_group"))
        g2 = QVBoxLayout(group2)
        self.autostart_check = QCheckBox(t("settings.autostart"))
        self.autostart_check.setToolTip(t("settings.autostart.tooltip"))
        g2.addWidget(self.autostart_check)
        self.start_to_tray_check = QCheckBox(t("settings.start_to_tray"))
        self.start_to_tray_check.setToolTip(t("settings.start_to_tray.tooltip"))
        g2.addWidget(self.start_to_tray_check)
        shortcut_btn = QPushButton(t("settings.desktop_shortcut"))
        shortcut_btn.clicked.connect(self._make_desktop_shortcut)
        g2.addWidget(shortcut_btn)
        lay.addWidget(group2)

        lay.addStretch()
        return w

    # ---------- вкладка «Звуки» ----------

    def _tab_sounds(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        info = QLabel(t("settings.sounds.info", path=paths.sounds_dir()))
        info.setObjectName("noteLabel")
        info.setWordWrap(True)
        lay.addWidget(info)

        found = paths.list_sounds()
        count_text = t("settings.sounds.count", count=len(found))
        if not found:
            count_text += t("settings.sounds.empty")
        count = QLabel(count_text)
        lay.addWidget(count)

        open_btn = QPushButton(t("settings.sounds.open"))
        open_btn.clicked.connect(lambda: system.open_folder(paths.sounds_dir()))
        lay.addWidget(open_btn)
        lay.addStretch()
        return w

    # ---------- вкладка «Поведение будильников» ----------

    def _tab_behavior(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        info = QLabel(t("settings.behavior.info"))
        info.setObjectName("noteLabel")
        info.setWordWrap(True)
        lay.addWidget(info)

        self.missed_combo = QComboBox()
        self.missed_combo.addItem(t("settings.missed.skip"), "skip")
        self.missed_combo.addItem(t("settings.missed.fire"), "fire")
        lay.addWidget(self.missed_combo)

        row = QHBoxLayout()
        row.addWidget(QLabel(t("settings.grace.label")))
        self.grace_spin = QSpinBox()
        self.grace_spin.setRange(1, 720)
        self.grace_spin.setSuffix(t("settings.grace.suffix"))
        self.grace_spin.setToolTip(t("settings.grace.tooltip"))
        row.addWidget(self.grace_spin)
        row.addStretch()
        lay.addLayout(row)

        lay.addStretch()
        return w

    # ---------- вкладка «Сервис» ----------

    def _tab_service(self) -> QWidget:
        w = QWidget()
        lay = QGridLayout(w)
        lay.setSpacing(8)

        backup_btn = QPushButton(t("settings.backup"))
        backup_btn.clicked.connect(self._backup)
        restore_btn = QPushButton(t("settings.restore"))
        restore_btn.clicked.connect(self._restore_alarms)
        exp_btn = QPushButton(t("settings.export"))
        exp_btn.clicked.connect(self._export_settings)
        imp_btn = QPushButton(t("settings.import"))
        imp_btn.clicked.connect(self._import_settings)
        reset_alarms_btn = QPushButton(t("settings.reset_alarms"))
        reset_alarms_btn.setObjectName("dangerButton")
        reset_alarms_btn.clicked.connect(self._reset_alarms)
        reset_cfg_btn = QPushButton(t("settings.reset_settings"))
        reset_cfg_btn.setObjectName("dangerButton")
        reset_cfg_btn.clicked.connect(self._reset_settings)
        reset_all_btn = QPushButton(t("settings.reset_all"))
        reset_all_btn.setObjectName("dangerButton")
        reset_all_btn.clicked.connect(self._reset_all)
        logs_btn = QPushButton(t("settings.logs"))
        logs_btn.clicked.connect(lambda: system.open_folder(paths.logs_dir()))
        pycache_btn = QPushButton(t("settings.pycache"))
        pycache_btn.setToolTip(t("settings.pycache.tooltip"))
        pycache_btn.clicked.connect(self._clean_pycache)

        lay.addWidget(backup_btn, 0, 0)
        lay.addWidget(restore_btn, 0, 1)
        lay.addWidget(exp_btn, 1, 0)
        lay.addWidget(imp_btn, 1, 1)
        lay.addWidget(reset_alarms_btn, 2, 0)
        lay.addWidget(reset_cfg_btn, 2, 1)
        lay.addWidget(reset_all_btn, 3, 0, 1, 2)
        lay.addWidget(logs_btn, 4, 0)
        lay.addWidget(pycache_btn, 4, 1)
        lay.setRowStretch(5, 1)
        return w

    # ---------- заполнение и сохранение ----------

    def _load_values(self) -> None:
        self.silent_check.setChecked(bool(self._config.get("silent_mode")))
        idx = self.lang_combo.findData(self._config.get("language", "ru"))
        self.lang_combo.setCurrentIndex(idx if idx >= 0 else 0)
        idx = self.close_combo.findData(self._config.get("close_action", "tray"))
        self.close_combo.setCurrentIndex(idx if idx >= 0 else 0)
        idx = self.missed_combo.findData(self._config.get("missed_policy", "skip"))
        self.missed_combo.setCurrentIndex(idx if idx >= 0 else 0)
        try:
            self.grace_spin.setValue(int(self._config.get("missed_grace_minutes", 15)))
        except (TypeError, ValueError):
            self.grace_spin.setValue(15)
        self.autostart_check.setChecked(bool(self._config.get("autostart")))
        self.start_to_tray_check.setChecked(bool(self._config.get("start_to_tray")))

    # ---------- откат сервисных операций ----------

    def _remember(self, restore) -> None:
        self._undo_stack.append(restore)

    def _snapshot_alarms(self) -> None:
        saved = copy.deepcopy(self._alarms.alarms)

        def restore():
            self._alarms.replace_all(saved)
            self._mainwin.reload_alarms()
        self._remember(restore)

    def _snapshot_settings(self) -> None:
        saved_cfg = copy.deepcopy(self._config.as_dict())
        saved_autostart = bool(self._config.get("autostart"))

        def restore():
            self._config.replace_from(saved_cfg)
            autostart_ok = bool(system.ensure_autostart(saved_autostart))
            self._mainwin.reload_settings()
            self._load_values()
            return autostart_ok
        self._remember(restore)

    def _rollback_service(self) -> bool:
        failed = []
        autostart_failed = False
        for restore in reversed(self._undo_stack):
            try:
                if restore() is False:
                    autostart_failed = True
                    failed.append(restore)
            except Exception as e:
                log.warning(t("log.rollback_failed"), e)
                failed.append(restore)
        self._undo_stack = list(reversed(failed))
        if failed:
            QMessageBox.warning(self, t("settings.rollback_fail.title"),
                                t("settings.rollback_fail.body"))
        if autostart_failed:
            QMessageBox.warning(self, t("settings.start_group"),
                                t("settings.autostart.sync_fail"))
        return not failed

    def reject(self) -> None:
        """«Отмена» (Esc / крестик) откатывает сервисные операции этого диалога."""
        if self._rollback_service():
            super().reject()

    def _apply(self) -> None:
        old_language = str(self._config.get("language", "ru"))
        old_autostart = bool(self._config.get("autostart"))
        language = str(self.lang_combo.currentData() or old_language)
        want_autostart = self.autostart_check.isChecked()
        autostart_ok = bool(system.ensure_autostart(want_autostart))
        if not autostart_ok:
            want_autostart = False
            self.autostart_check.setChecked(False)
        # одна перезапись JSON вместо серии мелких
        try:
            self._config.set_many({
                "language": language,
                "silent_mode": self.silent_check.isChecked(),
                "close_action": self.close_combo.currentData(),
                "missed_policy": self.missed_combo.currentData(),
                "missed_grace_minutes": self.grace_spin.value(),
                "autostart": want_autostart,
                "start_to_tray": self.start_to_tray_check.isChecked(),
            })
        except OSError as e:
            log.error(t("log.settings_save_failed"), e)
            autostart_rollback_ok = bool(system.ensure_autostart(old_autostart))
            if not autostart_rollback_ok:
                log.warning(t("log.rollback_failed"), t("settings.autostart"))
            QMessageBox.warning(self, t("settings.save_fail.title"),
                                t("settings.save_fail.body"))
            if not autostart_rollback_ok:
                QMessageBox.warning(self, t("settings.start_group"),
                                    t("settings.autostart.sync_fail"))
            return
        self._mainwin.apply_silent_mode(bool(self._config.get("silent_mode")))
        if language != old_language:
            QMessageBox.information(self, t("settings.language_group"),
                                    t("settings.language.restart"))
        if not autostart_ok:
            QMessageBox.warning(self, t("settings.start_group"),
                                t("settings.autostart.fail"))
        self._undo_stack.clear()  # подтверждено — откат больше не нужен
        self.accept()

    # ---------- сервисные операции ----------

    def _make_desktop_shortcut(self) -> None:
        ok = system.create_desktop_shortcut()
        if ok:
            QMessageBox.information(self, t("settings.shortcut.title"), t("settings.shortcut.ok"))
        else:
            QMessageBox.warning(self, t("settings.shortcut.title"), t("settings.shortcut.fail"))

    def _clean_pycache(self) -> None:
        removed = system.clean_pycache()
        if removed:
            QMessageBox.information(self, t("settings.cache.title"),
                                    t("settings.cache.done", count=removed))
        else:
            QMessageBox.information(self, t("settings.cache.title"), t("settings.cache.clean"))

    def _backup(self) -> None:
        dst = self._alarms.backup()
        if dst:
            QMessageBox.information(self, t("settings.backup.title"),
                                    t("settings.backup.ok", path=dst))
        else:
            QMessageBox.warning(self, t("settings.backup.title"), t("settings.backup.fail"))

    def _restore_alarms(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, t("settings.restore.pick"), "", t("common.json_filter"))
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if not isinstance(raw, dict):
                raise ValueError(t("settings.bad_object"))
            items = raw.get("alarms")
            if not isinstance(items, list):
                raise ValueError(t("settings.bad_structure"))
            alarms = parse_alarms(raw)
        except Exception as e:
            log.error(t("log.import_read_failed"), path, e)
            QMessageBox.warning(self, t("settings.import.title"),
                                t("settings.import.read_fail"))
            return
        if not alarms:
            QMessageBox.warning(self, t("settings.import.title"),
                                t("settings.no_valid_alarms"))
            return
        answer = QMessageBox.question(
            self, t("settings.import.alarms.title"),
            t("settings.import.alarms.question",
              current=plural_alarm(len(self._alarms.alarms)),
              alarms=plural_alarm(len(alarms))),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._snapshot_alarms()
            try:
                self._alarms.replace_all(alarms)
            except (OSError, ValueError) as e:
                self._undo_stack.pop()
                log.error(t("log.state_save_failed"), e)
                QMessageBox.warning(self, t("alarms.save_fail.title"),
                                    t("alarms.save_fail.body"))
                return
            if not self._mainwin.reload_alarms():
                return
            QMessageBox.information(self, t("settings.import.title"),
                                    t("settings.import.alarms.ok",
                                      alarms=plural_alarm(len(alarms))))

    def _export_settings(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, t("settings.export.pick"), "koala_settings.json", t("common.json_filter"))
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self._config.as_dict(), f, ensure_ascii=False, indent=2)
            QMessageBox.information(self, t("settings.export.title"), t("settings.export.ok"))
        except Exception as e:
            log.error(t("log.export_failed"), path, e)
            QMessageBox.warning(self, t("settings.export.title"),
                                t("settings.export.fail"))

    def _import_settings(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, t("settings.import.settings.pick"), "", t("common.json_filter"))
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if not isinstance(raw, dict):
                raise ValueError(t("settings.bad_object"))
            if not set(raw) <= set(DEFAULT_CONFIG):
                raise ValueError(t("settings.bad_structure"))
            candidate = ConfigStore._parse({**self._config.as_dict(), **raw})
        except Exception as e:
            log.error(t("log.import_read_failed"), path, e)
            QMessageBox.warning(self, t("settings.import.title"),
                                t("settings.import.read_fail"))
            return
        self._snapshot_settings()
        try:
            autostart_ok = bool(system.ensure_autostart(bool(candidate["autostart"])))
            if not autostart_ok:
                candidate["autostart"] = False
            self._config.replace_from(candidate)
        except OSError as e:
            self._undo_stack.pop()
            log.error(t("log.settings_save_failed"), e)
            autostart_rollback_ok = bool(system.ensure_autostart(
                bool(self._config.get("autostart"))))
            QMessageBox.warning(self, t("settings.save_fail.title"),
                                t("settings.save_fail.body"))
            if not autostart_rollback_ok:
                QMessageBox.warning(self, t("settings.start_group"),
                                    t("settings.autostart.sync_fail"))
            return
        if not self._mainwin.reload_settings():
            return
        self._load_values()
        if not autostart_ok:
            QMessageBox.warning(self, t("settings.start_group"),
                                t("settings.autostart.fail"))
        QMessageBox.information(self, t("settings.import.title"),
                                t("settings.import.settings.ok"))

    def _reset_alarms(self) -> None:
        if self._confirm(t("settings.reset_alarms.title"), t("settings.reset_alarms.body")):
            self._snapshot_alarms()
            try:
                self._alarms.replace_all([])
            except (OSError, ValueError) as e:
                self._undo_stack.pop()
                log.error(t("log.state_save_failed"), e)
                QMessageBox.warning(self, t("alarms.save_fail.title"),
                                    t("alarms.save_fail.body"))
                return
            self._mainwin.reload_alarms()

    def _reset_settings(self) -> None:
        if self._confirm(t("settings.reset_settings.title"), t("settings.reset_settings.body")):
            self._snapshot_settings()
            try:
                self._config.reset_defaults()
            except OSError as e:
                self._undo_stack.pop()
                log.error(t("log.settings_save_failed"), e)
                QMessageBox.warning(self, t("settings.save_fail.title"),
                                    t("settings.save_fail.body"))
                return
            if not system.ensure_autostart(False):
                QMessageBox.warning(self, t("settings.start_group"),
                                    t("settings.autostart.sync_fail"))
            self._mainwin.reload_settings()
            self._load_values()

    def _reset_all(self) -> None:
        if self._confirm(t("settings.reset_all.title"), t("settings.reset_all.body")):
            self._snapshot_alarms()
            self._snapshot_settings()
            try:
                self._alarms.replace_all([])
            except (OSError, ValueError) as e:
                del self._undo_stack[-2:]
                log.error(t("log.state_save_failed"), e)
                QMessageBox.warning(self, t("alarms.save_fail.title"),
                                    t("alarms.save_fail.body"))
                return
            try:
                self._config.reset_defaults()
            except OSError as e:
                self._rollback_service()
                log.error(t("log.settings_save_failed"), e)
                QMessageBox.warning(self, t("settings.save_fail.title"),
                                    t("settings.save_fail.body"))
                return
            if not system.ensure_autostart(False):
                QMessageBox.warning(self, t("settings.start_group"),
                                    t("settings.autostart.sync_fail"))
            self._mainwin.reload_alarms()
            self._mainwin.reload_settings()
            self._load_values()

    def _confirm(self, title: str, text: str) -> bool:
        answer = QMessageBox.question(
            self, title, text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes
