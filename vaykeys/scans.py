"""Scans as attachments: find a scanned file and attach it to the open Outlook mail.

The scans folder is only read. Outlook makes its own copy of the file inside the
mail; the original file is never moved, renamed or changed.
"""
import os
import threading
import time
from pathlib import Path

from PySide6.QtCore import QObject, Signal

DEFAULT_SCANS_FOLDER = str(Path.home() / "Documents" / "Scans")
RESCAN_AFTER_SECONDS = 10
SKIP_NAMES = {"desktop.ini", "thumbs.db", ".ds_store"}
SKIP_SUFFIXES = {".lnk", ".tmp", ".part", ".crdownload", ".ini", ".db"}


def find_scans_folder(near=()):
    """Look for a folder called 'scans' (any case, spaces ignored) near the documents.

    Checks the given folders and their parent folders, then Documenten, Bureaublad
    and OneDrive. Returns the path as text, or "" if none is found.
    """
    home = Path.home()
    bases = []
    for folder in near:
        p = Path(folder).expanduser()
        while True:
            bases.append(p)
            if p == home or p.parent == p:
                break
            p = p.parent
    for sub in ("Documents", "Documenten", "Desktop", "Bureaublad",
                "OneDrive/Documents", "OneDrive/Documenten", "OneDrive/Desktop", "OneDrive/Bureaublad"):
        bases.append(home / sub)
    bases.append(home)
    seen = set()
    for base in bases:
        if base in seen:
            continue
        seen.add(base)
        try:
            children = list(os.scandir(base))
        except OSError:
            continue
        for entry in children:
            if entry.is_dir() and entry.name.strip().casefold() == "scans":
                return entry.path
    return ""


def _norm(value):
    return " ".join(value.casefold().replace("_", " ").replace("-", " ").split())


def scan_files(folder):
    """[(searchable text, Path, mtime)] for every file in *folder* and its subfolders, newest first."""
    folder = Path(folder).expanduser()
    if not folder.is_dir():
        raise FileNotFoundError(f"De map met scans bestaat niet:\n{folder}")
    items = []
    for root, dirs, files in os.walk(folder, onerror=lambda _e: None):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        rel = os.path.relpath(root, folder)
        rel = "" if rel == "." else rel
        for name in files:
            low = name.casefold()
            if low.startswith(("~$", ".")) or low in SKIP_NAMES or os.path.splitext(low)[1] in SKIP_SUFFIXES:
                continue
            path = Path(root) / name
            try:
                mtime = path.stat().st_mtime
            except OSError:
                continue
            items.append((_norm(os.path.join(rel, name)), path, mtime))
    items.sort(key=lambda it: it[2], reverse=True)
    return items


def match_files(items, query, limit=40):
    """Files whose name (or subfolder) contains every word of *query*, newest first."""
    words = _norm(query).split()
    if not words:
        return [path for _t, path, _m in items[:15]]  # nothing typed: the newest scans
    return [path for text, path, _m in items if all(w in text for w in words)][:limit]


class ScanLibrary(QObject):
    """The list of scans, kept in memory and refreshed in the background."""
    indexed = Signal()

    def __init__(self, folder):
        super().__init__()
        self.folder = folder
        self.items = None
        self.error = ""
        self.scanned_at = 0.0
        self.scanning = False
        self._gen = 0
        self.refresh()

    def set_folder(self, folder):
        self.folder = folder
        self.items = None
        self.refresh()

    def refresh(self, wait=False):
        self._gen += 1
        gen, folder = self._gen, self.folder
        self.scanning = True
        if wait:
            self._scan(gen, folder)
        else:
            threading.Thread(target=self._scan, args=(gen, folder), daemon=True).start()

    def refresh_if_old(self):
        if not self.scanning and time.time() - self.scanned_at > RESCAN_AFTER_SECONDS:
            self.refresh()

    def _scan(self, gen, folder):
        try:
            items, error = scan_files(folder), ""
        except Exception as exc:
            items, error = [], str(exc)
        if gen != self._gen:
            return
        self.items, self.error = items, error
        self.scanned_at = time.time()
        self.scanning = False
        self.indexed.emit()

    def search(self, query):
        if self.items is None:
            self.refresh(wait=True)
        if self.error:
            raise FileNotFoundError(self.error)
        return match_files(self.items, query)


# --- attaching ---------------------------------------------------------------
class NoMailOpen(Exception):
    pass


OL_INSPECTOR = 35


def attach_with_outlook(paths):
    """Add *paths* as attachments to the mail that is open in (classic) Outlook.

    Works for a mail in its own window and for a reply in the reading pane.
    Returns the subject of the mail (for the confirmation).
    """
    import pythoncom
    import win32com.client
    pythoncom.CoInitialize()
    try:
        app = win32com.client.GetActiveObject("Outlook.Application")
    except Exception:
        app = win32com.client.Dispatch("Outlook.Application")  # Outlook runs only once: this is the same one
    win = app.ActiveWindow()
    item = None
    if win is not None:
        if win.Class == OL_INSPECTOR:
            item = win.CurrentItem
        else:
            try:
                item = win.ActiveInlineResponse  # replying in the reading pane
            except Exception:
                item = None
    if item is None:
        raise NoMailOpen("Open eerst een nieuwe mail (of klik op Beantwoorden) en probeer opnieuw.")
    if getattr(item, "Sent", False):
        raise NoMailOpen("Deze mail is al verzonden. Open een nieuwe mail of klik op Beantwoorden.")
    for path in paths:
        item.Attachments.Add(str(path))
    try:
        return item.Subject or ""
    except Exception:
        return ""
