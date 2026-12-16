"""Reusable UI pieces for Vaykeys."""
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QRectF, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap, QLinearGradient, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPlainTextEdit,
    QPushButton, QVBoxLayout, QWidget, QApplication, QListWidgetItem
)

from .themes import THEMES


# --- small factories ---------------------------------------------------------
def label(text, obj=None, wrap=False):
    w = QLabel(text)
    if obj:
        w.setObjectName(obj)
    if wrap:
        w.setWordWrap(True)
    return w


def button(text, kind=None, tooltip=None):
    b = QPushButton(text)
    b.setCursor(Qt.PointingHandCursor)
    if kind:
        b.setProperty(kind, True)
    if tooltip:
        b.setToolTip(tooltip)
    return b


def card(spacing=10, margins=(20, 18, 20, 18), obj="card"):
    frame = QFrame()
    frame.setObjectName(obj)
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    return frame, lay


def tip(text):
    frame, lay = card(4, (14, 10, 14, 10), "tip")
    lay.addWidget(label("💡  " + text, "help", wrap=True))
    return frame


def field(caption_text, widget, help_text=None):
    box = QVBoxLayout()
    box.setSpacing(5)
    box.addWidget(label(caption_text.upper(), "caption"))
    if isinstance(widget, QWidget):
        box.addWidget(widget)
    else:
        box.addLayout(widget)
    if help_text:
        box.addWidget(label(help_text, "help", wrap=True))
    return box


def make_icon(theme_key="aurora", size=64, paused=False):
    t = THEMES[theme_key]
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    grad = QLinearGradient(0, 0, size, size)
    c1, c2 = QColor(t["accent"]), QColor(t["accent2"])
    if paused:
        c1, c2 = QColor("#7C7C88"), QColor("#55555F")
    grad.setColorAt(0, c1)
    grad.setColorAt(1, c2)
    path = QPainterPath()
    path.addRoundedRect(QRectF(2, 2, size - 4, size - 4), size * 0.26, size * 0.26)
    p.fillPath(path, grad)
    p.setPen(QColor(t["onAccent"]) if not paused else QColor("white"))
    f = QFont("Segoe UI", int(size * 0.46))
    f.setBold(True)
    p.setFont(f)
    p.drawText(QRectF(0, 0, size, size * 0.98), Qt.AlignCenter, "V")
    p.end()
    return QIcon(pm)


# --- style preview -----------------------------------------------------------
class ThemePreview(QWidget):
    def __init__(self, key):
        super().__init__()
        self.t = THEMES[key]
        self.setMinimumHeight(150)

    def paintEvent(self, _):
        t = self.t
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        rad = 6 if t["radius"] == "4px" else 12

        def rr(rect, color, radius=rad):
            path = QPainterPath()
            path.addRoundedRect(rect, radius, radius)
            p.fillPath(path, color)

        rr(r, QColor(t["bg"]))
        if r.height() < 100:  # compact swatch
            grad = QLinearGradient(0, 0, r.width(), 0)
            grad.setColorAt(0, QColor(t["accent"]))
            grad.setColorAt(1, QColor(t["accent2"]))
            c = QRectF(r.x() + 12, r.y() + 12, r.width() - 24, r.height() - 24)
            rr(c, QColor(t["surface"]), 6)
            rr(QRectF(c.x() + 10, c.y() + 10, c.width() * 0.5, 7), QColor(t["text"]), 3)
            rr(QRectF(c.x() + 10, c.y() + 23, c.width() * 0.35, 6), QColor(t["muted"]), 3)
            rr(QRectF(c.right() - 52, c.bottom() - 20, 42, 12), grad, 4)
            p.end()
            return
        side = QRectF(r.x(), r.y(), r.width() * 0.27, r.height())
        rr(side, QColor(t["sidebar"]))
        p.setPen(QColor(t["border"]))
        p.drawLine(side.topRight(), side.bottomRight())
        grad = QLinearGradient(0, 0, r.width(), 0)
        grad.setColorAt(0, QColor(t["accent"]))
        grad.setColorAt(1, QColor(t["accent2"]))
        rr(QRectF(side.x() + 10, side.y() + 12, 18, 18), grad, 5)
        for i in range(4):
            y = side.y() + 44 + i * 22
            if i == 1:
                rr(QRectF(side.x() + 7, y - 4, side.width() - 14, 18), QColor(t["accent"]) if t["accent"] == t["accent2"]
                   else QColor(t["selected"]), 5)
            rr(QRectF(side.x() + 14, y + 1, side.width() * 0.5, 7), QColor(t["muted"]), 3)
        main_x = side.right() + 14
        rr(QRectF(main_x, r.y() + 14, r.width() * 0.32, 11), QColor(t["text"]), 4)
        c = QRectF(main_x, r.y() + 36, r.right() - main_x - 14, r.height() - 50)
        rr(c, QColor(t["surface"]))
        p.setPen(QColor(t["border"]))
        path = QPainterPath()
        path.addRoundedRect(c, rad, rad)
        p.drawPath(path)
        for i in range(3):
            rr(QRectF(c.x() + 12, c.y() + 14 + i * 20, c.width() * (0.75 - i * 0.15), 8), QColor(t["muted"]), 3)
        rr(QRectF(c.x() + 12, c.bottom() - 30, 70, 20), grad, 5 if rad > 6 else 3)
        rr(QRectF(c.x() + 90, c.bottom() - 30, 50, 20), QColor(t["hover"]), 5 if rad > 6 else 3)
        p.end()


# --- document picker ---------------------------------------------------------
class DocPickerDialog(QDialog):
    """Small window with one field: type the surname, press Enter.

    While typing, the matching ID documents appear right away (the list of
    documents is kept in memory), followed by the scans with that name.
    Enter takes the highlighted row: an ID document inserts the aanhef, a scan
    is attached to the mail. ↑↓ choose. Nothing is ever written or changed.
    """
    HINT = "Typ de achternaam en druk op Enter."
    MAX_SCANS = 10

    def __init__(self, block, parent=None, test_mode=False, library=None, scans=None):
        super().__init__(parent)
        if library is None:
            from .library import Library
            library = Library(block, prefetch=False)
        self.library = library
        self.scans = scans
        self.block = block
        self.matches = []       # ID documents shown
        self.rows = []          # [("doc" | "scan", Path)] in list order
        self.selected_text = ""
        self.selected_path = None
        self.selected_paths = []  # scans to attach
        self.setWindowTitle("Vaykeys")
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint | Qt.WindowCloseButtonHint)
        self.setFixedWidth(500 if scans is not None else 440)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(8)
        lay.addWidget(label("ACHTERNAAM" + ("  ·  PROBEREN" if test_mode else ""), "caption"))
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("bv. Vermeulen")
        f = self.search_box.font()
        f.setPointSize(f.pointSize() + 4)
        self.search_box.setFont(f)
        self.search_box.setMinimumHeight(46)
        lay.addWidget(self.search_box)

        self.results = QListWidget()
        self.results.setMaximumHeight(150)
        self.results.hide()
        lay.addWidget(self.results)
        self.status = label(self.HINT, "help", wrap=True)
        lay.addWidget(self.status)

        self.search_box.returnPressed.connect(self.on_enter)
        self.search_box.textEdited.connect(self.on_edit)
        self.results.itemActivated.connect(lambda _: self.choose(self.results.currentRow()))
        self.search_box.installEventFilter(self)
        self.adjustSize()
        self.library.refresh_if_old()   # new documents show up without restarting
        self.library.warm_word()        # old .doc files: Word starts while you type
        if self.scans is not None:
            self.scans.refresh_if_old()

    # arrow keys in the name field move through the list (skipping the headers)
    def eventFilter(self, obj, event):
        if obj is self.search_box and event.type() == event.Type.KeyPress and self.results.isVisible():
            if event.key() in (Qt.Key_Down, Qt.Key_Up):
                step = 1 if event.key() == Qt.Key_Down else -1
                row = self.results.currentRow() + step
                while 0 <= row < self.results.count() and not self._choosable(row):
                    row += step
                if 0 <= row < self.results.count():
                    self.results.setCurrentRow(row)
                return True
        return super().eventFilter(obj, event)

    def _choosable(self, row):
        return 0 <= row < len(self.rows) and self.rows[row] is not None

    def showEvent(self, event):
        super().showEvent(event)
        self.raise_()
        self.activateWindow()
        from . import winapi
        if winapi.IS_WINDOWS:  # opened by a hotkey while Word/Outlook has the focus
            try:
                winapi.activate(int(self.winId()))
            except Exception:
                pass
        self.search_box.setFocus()

    def set_status(self, text):
        self.status.setText(text)
        self.adjustSize()

    def find_scans(self, query):
        if self.scans is None or self.scans.items is None or self.scans.error:
            return []
        try:
            return self.scans.search(query)[:self.MAX_SCANS]
        except Exception:
            return []

    def _header(self, text):
        item = QListWidgetItem(text)
        item.setFlags(Qt.NoItemFlags)
        f = item.font()
        f.setPointSize(max(7, f.pointSize() - 2))
        f.setBold(True)
        item.setFont(f)
        self.results.addItem(item)
        self.rows.append(None)

    def show_matches(self, query, exact, similar, live=False):
        self.matches = exact + similar  # exact '<naam> id' first, then similar names
        scan_paths = self.find_scans(query)
        self.rows = []
        self.results.clear()
        if not self.matches and not scan_paths:
            self.results.hide()
            self.adjustSize()
            return
        root = self.library.folder
        stems = [p.stem.casefold() for p in self.matches]
        if self.matches and scan_paths:
            self._header("AANHEF INVOEGEN")
        for path in self.matches:
            # Same file name in two subfolders: show the subfolder too.
            try:
                text = str(path.relative_to(root)) if stems.count(path.stem.casefold()) > 1 else path.stem
            except ValueError:
                text = path.stem
            item = QListWidgetItem(text)
            item.setToolTip(str(path))
            self.results.addItem(item)
            self.rows.append(("doc", path))
        if scan_paths:
            import datetime
            self._header("SCAN ALS BIJLAGE")
            for path in scan_paths:
                try:
                    when = datetime.datetime.fromtimestamp(path.stat().st_mtime).strftime("%d-%m-%Y")
                except OSError:
                    when = ""
                item = QListWidgetItem(f"📎  {path.name}" + (f"   ·   {when}" if when else ""))
                item.setToolTip(str(path))
                self.results.addItem(item)
                self.rows.append(("scan", path))
        first = next(i for i, r in enumerate(self.rows) if r is not None)
        self.results.setCurrentRow(first)
        self.results.setMaximumHeight(150 if not scan_paths else 300)
        self.results.show()
        if not self.matches:
            self.set_status(f"Geen ID-document voor '{query}', wel scans. Kies met ↑↓ en Enter = bijlage.")
        elif len(self.rows) == 1:
            self.set_status("Druk Enter om in te voegen.")
        elif exact:
            extra = " Scan als bijlage? ↓ en Enter." if scan_paths else ""
            if len(self.matches) > 1:
                extra = " Andere naam" + (" of scan" if scan_paths else "") + "? Kies met ↑↓ en Enter."
            self.set_status(f"Enter = aanhef van {self.results.item(first).text()}.{extra}")
        elif live:
            self.set_status("Kies met ↑↓ en druk Enter.")
        else:
            self.set_status(f"Geen '{query} id' gevonden. Bedoel je… (↑↓ en Enter)")

    def on_edit(self, text):
        """Show the matching names while typing (from memory, so instant)."""
        query = text.strip()
        if len(query) < 2 or self.library.entries is None:
            self.matches, self.rows = [], []
            self.results.hide()
            self.set_status(self.HINT)
            return
        try:
            exact, similar = self.library.search(query)
        except Exception:
            exact, similar = [], []  # shown on Enter
        self.show_matches(query, exact, similar, live=True)
        if not self.rows:
            self.set_status(f"Nog geen ID-document of scan voor '{query}'.")

    def on_enter(self):
        query = self.search_box.text().strip()
        if not query:
            return
        if self.results.isVisible() and self._choosable(self.results.currentRow()):
            self.choose(self.results.currentRow())
            return
        try:
            exact, similar = self.library.search(query, rescan_if_missing=True)
        except Exception as exc:
            if not self.find_scans(query):
                self.set_status(f"⚠  {exc}")
                return
            exact, similar = [], []
        self.show_matches(query, exact, similar)
        if not self.rows:
            self.set_status(f"⚠  Geen document '{query} id' gevonden.")
        elif len(self.rows) == 1:
            self.choose(0)

    def choose(self, row):
        if not self._choosable(row):
            return
        kind, path = self.rows[row]
        if kind == "scan":
            self.selected_paths = [path]
            self.accept()
            return
        job = self.library.request(path)
        if not job.done.is_set():
            self.set_status(f"{path.name} wordt gelezen…")
            self.search_box.setEnabled(False)
            while not job.done.wait(0.02):
                QApplication.processEvents()
            self.search_box.setEnabled(True)
            self.search_box.setFocus()
        if job.error:
            self.set_status(f"⚠  {path.name}: {job.error}")
            return
        self.selected_text = job.text
        self.selected_path = path
        self.accept()


class ScanPickerDialog(QDialog):
    """Small window to pick one or more scans to attach to the open mail.

    Shows the newest scans right away; typing filters on the file name (and
    subfolder). Enter attaches the highlighted file(s). Nothing is changed.
    """
    HINT = "Typ een naam of een woord uit de bestandsnaam. Enter = bijlage toevoegen."

    def __init__(self, library, parent=None, test_mode=False):
        super().__init__(parent)
        self.library = library
        self.matches = []
        self.selected_paths = []
        self.setWindowTitle("Vaykeys — scan als bijlage")
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint | Qt.WindowCloseButtonHint)
        self.setFixedWidth(560)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(8)
        lay.addWidget(label("SCAN ALS BIJLAGE" + ("  ·  PROBEREN" if test_mode else ""), "caption"))
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("bv. Vermeulen beschikking")
        f = self.search_box.font()
        f.setPointSize(f.pointSize() + 4)
        self.search_box.setFont(f)
        self.search_box.setMinimumHeight(46)
        lay.addWidget(self.search_box)

        self.results = QListWidget()
        self.results.setSelectionMode(QListWidget.ExtendedSelection)
        self.results.setMinimumHeight(260)
        lay.addWidget(self.results)
        self.status = label(self.HINT, "help", wrap=True)
        lay.addWidget(self.status)

        self.search_box.returnPressed.connect(self.on_enter)
        self.search_box.textEdited.connect(self.refresh_list)
        self.results.itemActivated.connect(lambda _: self.on_enter())
        self.search_box.installEventFilter(self)
        self.results.installEventFilter(self)
        self.library.indexed.connect(lambda: self.refresh_list(self.search_box.text()))
        self.library.refresh_if_old()   # a scan made a minute ago shows up too
        self.refresh_list("")

    def eventFilter(self, obj, event):
        if event.type() == event.Type.KeyPress:
            key, mods = event.key(), event.modifiers()
            if obj is self.search_box and key in (Qt.Key_Down, Qt.Key_Up) and self.results.count():
                step = 1 if key == Qt.Key_Down else -1
                row = max(0, min(self.results.count() - 1, self.results.currentRow() + step))
                if mods & Qt.ShiftModifier:   # Shift+↑↓: several files at once
                    self.results.setCurrentRow(row, self.results.selectionModel().SelectionFlag.Select)
                else:
                    self.results.setCurrentRow(row)
                return True
            if obj is self.results and key in (Qt.Key_Return, Qt.Key_Enter):
                self.on_enter()
                return True
        return super().eventFilter(obj, event)

    def showEvent(self, event):
        super().showEvent(event)
        self.raise_()
        self.activateWindow()
        from . import winapi
        if winapi.IS_WINDOWS:
            try:
                winapi.activate(int(self.winId()))
            except Exception:
                pass
        self.search_box.setFocus()

    def refresh_list(self, text):
        if self.library.items is None:
            self.results.clear()
            self.status.setText("De map met scans wordt doorzocht…")
            return
        try:
            self.matches = self.library.search(text)
        except Exception as exc:
            self.matches = []
            self.results.clear()
            self.status.setText(f"⚠  {exc}\nKies de juiste map in Vaykeys (Map met scans → Wijzigen…).")
            return
        import datetime
        self.results.clear()
        root = Path(self.library.folder)
        for path in self.matches:
            try:
                when = datetime.datetime.fromtimestamp(path.stat().st_mtime).strftime("%d-%m-%Y %H:%M")
            except OSError:
                when = ""
            try:
                sub = str(path.parent.relative_to(root))
            except ValueError:
                sub = ""
            item = QListWidgetItem(f"{path.name}\n{when}" + (f"   ·   {sub}" if sub and sub != "." else ""))
            item.setToolTip(str(path))
            self.results.addItem(item)
        if self.matches:
            self.results.setCurrentRow(0)
        query = text.strip()
        if not query:
            self.status.setText("Dit zijn je nieuwste scans. " + self.HINT)
        elif not self.matches:
            self.status.setText(f"Geen scan gevonden met '{query}' in de naam.")
        elif len(self.matches) == 1:
            self.status.setText("Druk Enter om deze scan toe te voegen.")
        else:
            self.status.setText(f"{len(self.matches)} scans, nieuwste bovenaan. Kies met ↑↓ "
                                "(Shift+↑↓ voor meerdere) en druk Enter.")

    def on_enter(self):
        rows = sorted(i.row() for i in self.results.selectedIndexes())
        paths = [self.matches[r] for r in rows if 0 <= r < len(self.matches)]
        if not paths:
            return
        self.selected_paths = paths
        self.accept()


class KeyBadge(QLabel):
    def __init__(self, text):
        super().__init__(text)
        self.setObjectName("kbd")
