"""Журнал работы приложения с ротацией и очисткой старых копий."""
import logging
import os
import sys
import time
from logging.handlers import RotatingFileHandler

from .i18n import t
from .paths import logs_dir

_initialized = False
LOG_RETENTION_DAYS = 14
LOG_CLEANUP_INTERVAL_DAYS = 14
_CLEANUP_MARKER = ".log-cleanup"
log = logging.getLogger("koala")


def setup_logging() -> None:
    global _initialized
    if _initialized:
        return
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")

    log_dir = logs_dir()
    os.makedirs(log_dir, exist_ok=True)
    fh = RotatingFileHandler(
        os.path.join(log_dir, "app.log"), maxBytes=512 * 1024, backupCount=3, encoding="utf-8"
    )
    fh.setFormatter(fmt)
    root.addHandler(fh)

    if not getattr(sys, "frozen", False):
        ch = logging.StreamHandler()
        ch.setFormatter(fmt)
        root.addHandler(ch)

    cleanup_old_logs()

    def _hook(exc_type, exc_value, exc_tb):
        logging.getLogger("koala").critical(t("log.uncaught"),
                                            exc_info=(exc_type, exc_value, exc_tb))
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = _hook
    _initialized = True


def cleanup_old_logs() -> int:
    log_dir = logs_dir()
    os.makedirs(log_dir, exist_ok=True)
    marker = os.path.join(log_dir, _CLEANUP_MARKER)
    now = time.time()
    interval = LOG_CLEANUP_INTERVAL_DAYS * 24 * 60 * 60
    try:
        if now - os.path.getmtime(marker) < interval:
            return 0
    except OSError:
        pass

    cutoff = now - LOG_RETENTION_DAYS * 24 * 60 * 60
    try:
        names = os.listdir(log_dir)
    except OSError as e:
        log.warning(t("log.old_logs_cleanup_failed"), log_dir, e)
        return 0

    removed = 0
    failed = False
    for name in names:
        if not name.startswith("app.log."):
            continue
        path = os.path.join(log_dir, name)
        try:
            if os.path.isfile(path) and os.path.getmtime(path) < cutoff:
                os.remove(path)
                removed += 1
        except OSError as e:
            failed = True
            log.warning(t("log.old_logs_cleanup_failed"), path, e)

    if not failed:
        try:
            with open(marker, "w", encoding="utf-8") as f:
                f.write(str(int(now)))
            os.utime(marker, (now, now))
        except OSError as e:
            log.warning(t("log.old_logs_cleanup_failed"), marker, e)
    if removed:
        log.info(t("log.old_logs_cleaned"), removed)
    return removed


def get_logger(name: str = "koala") -> logging.Logger:
    return logging.getLogger(name)
