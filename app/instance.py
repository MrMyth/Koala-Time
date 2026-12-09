"""Защита от одновременного запуска нескольких экземпляров приложения."""
import hashlib
import os

from PySide6.QtCore import QLockFile, QObject
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from .i18n import t
from .logger import get_logger
from .paths import settings_dir

log = get_logger()

KEY = "KoalaTimeSingleInstance"


class SingleInstance(QObject):
    def __init__(self):
        super().__init__()
        self._server = None
        self._lock = QLockFile(os.path.join(settings_dir(), "instance.lock"))
        identity = os.path.normcase(os.path.realpath(settings_dir())).encode("utf-8")
        self._key = f"{KEY}-{hashlib.sha256(identity).hexdigest()[:16]}"
        self._locked = False

    def is_already_running(self) -> bool:
        """Атомарно занять lock; при занятом lock попросить показать окно."""
        if self._locked:
            return False
        if not self._lock.tryLock(0):
            self._send_show()
            return True
        self._locked = True
        return False

    def _send_show(self) -> None:
        sock = QLocalSocket()
        sock.connectToServer(self._key)
        if sock.waitForConnected(300):
            try:
                sock.write(b"show\n")
                sock.flush()
                sock.waitForBytesWritten(200)
            except Exception:
                pass
            sock.disconnectFromServer()

    def start_listening(self, on_show) -> bool:
        """Запустить IPC только после удержания lock."""
        if self._server is not None:
            return True
        if not self._locked:
            log.error(t("log.instance_server_failed"), t("log.instance_lock_not_held"))
            return False

        # Имя сокета можно очищать только после атомарного захвата lock.
        QLocalServer.removeServer(self._key)
        self._server = QLocalServer()
        if not self._server.listen(self._key):
            log.error(t("log.instance_server_failed"), self._server.errorString())
            return False
        self._server.newConnection.connect(lambda: self._accept(on_show))
        return True

    def _accept(self, on_show) -> None:
        if self._server is None:
            return
        sock = self._server.nextPendingConnection()
        if sock is None:
            return

        def _read():
            data = bytes(sock.readAll())
            sock.deleteLater()
            if b"show" in data:
                on_show()

        sock.readyRead.connect(_read)

    def release(self) -> None:
        """Освободить сервер и lock; идемпотентен."""
        server = self._server
        self._server = None
        if server is not None:
            try:
                server.close()
                server.deleteLater()
            except Exception:
                pass

        if not self._locked:
            return
        try:
            # Даже при освобождении имени сначала должен удерживаться lock.
            QLocalServer.removeServer(self._key)
        except Exception:
            pass
        try:
            self._lock.unlock()
        finally:
            self._locked = False
