import os
import sys
import traceback
from pathlib import Path

LOG = Path.home() / ".vaykeys" / "fouten.log"


def report_error(exc_type, exc, tb):
    """Without a console (pythonw) errors would vanish: write them down and show them."""
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")
    except OSError:
        pass
    if sys.stderr:
        sys.stderr.write(text)
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, f"Vaykeys liep vast:\n\n{exc}\n\nDetails staan in {LOG}",
                                         "Vaykeys", 0x10)


sys.excepthook = report_error


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    from PySide6.QtWidgets import QApplication, QMessageBox
    from vaykeys.window import MainWindow, APP_NAME

    from PySide6.QtNetwork import QLocalServer, QLocalSocket

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)  # keeps running in the tray

    # Only one Vaykeys at a time: a second start (e.g. the shortcut) just shows the running one.
    pipe = f"Vaykeys-{os.environ.get('USERNAME') or os.environ.get('USER') or 'user'}"
    other = QLocalSocket()
    other.connectToServer(pipe)
    if other.waitForConnected(300):
        if "--minimized" not in sys.argv:
            if os.name == "nt":
                import ctypes
                ctypes.windll.user32.AllowSetForegroundWindow(-1)  # let the running Vaykeys come to the front
            other.write(b"show")
            other.waitForBytesWritten(300)
        other.disconnectFromServer()
        return
    QLocalServer.removeServer(pipe)
    server = QLocalServer()
    server.listen(pipe)

    window = MainWindow()

    def on_other_start():
        conn = server.nextPendingConnection()
        if conn is not None:
            conn.waitForReadyRead(300)
            if bytes(conn.readAll()) == b"show":
                window.show_window()
            conn.deleteLater()

    server.newConnection.connect(on_other_start)
    if "--minimized" not in sys.argv:
        window.show()
        if not window.listeners_ok and window.listener_error:
            QMessageBox.warning(window, APP_NAME, window.listener_error.replace("⚠  ", ""))
    sys.exit(app.exec())


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        report_error(*sys.exc_info())
        sys.exit(1)
