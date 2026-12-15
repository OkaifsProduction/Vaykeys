"""Fast, read-only access to the ID documents.

Vaykeys keeps two things in memory (never on disk) so that searching is instant:
  - the list of ID documents in the folder, refreshed in the background;
  - the aanhef of documents it has already read, re-read only when the file changes.

All reading happens on one background thread. The documents are only opened to
read; nothing is ever written to them.
"""
import itertools
import os
import queue
import threading
import time

from PySide6.QtCore import QObject, Signal

from .documents import WordReader, extract_block, match_index, scan_folder

PREFETCH_SUFFIXES = {".docx", ".docm", ".txt"}  # fast to read without Word
WORD_IDLE_SECONDS = 600                           # close the hidden Word after 10 minutes unused
RESCAN_AFTER_SECONDS = 20


class _Job:
    def __init__(self, path=None, kind="read"):
        self.path, self.kind = path, kind
        self.done = threading.Event()
        self.text = None
        self.error = None


class Library(QObject):
    indexed = Signal()  # the list of documents was (re)built

    def __init__(self, block, prefetch=True):
        super().__init__()
        self.block = dict(block)
        self.prefetch = prefetch
        self.entries = None      # [(surname, Path)] once scanned
        self.total = 0
        self.error = ""
        self.scanned_at = 0.0
        self.scanning = False
        self._gen = 0
        self._cache = {}         # path -> (mtime, size, text | None, error | None)
        self._jobs = queue.PriorityQueue()
        self._seq = itertools.count()
        self._worker = threading.Thread(target=self._work, daemon=True, name="Vaykeys-lezer")
        self._worker.start()
        self.refresh()

    # ------------------------------------------------------------ the index
    @property
    def folder(self):
        return self.block.get("folder", "")

    def set_folder(self, folder):
        self.block["folder"] = folder
        self.entries = None
        self.refresh()

    def refresh(self, wait=False):
        """Rescan the folder in the background (or right away with wait=True)."""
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
            entries, total = scan_folder(folder)
            error = ""
        except Exception as exc:
            entries, total, error = [], 0, str(exc)
        if gen != self._gen:
            return  # the folder was changed meanwhile
        self.entries, self.total, self.error = entries, total, error
        self.scanned_at = time.time()
        self.scanning = False
        self.indexed.emit()
        if self.prefetch:
            for _name, path in entries:
                if path.suffix.casefold() in PREFETCH_SUFFIXES and not self._cached(path):
                    self._jobs.put((10, next(self._seq), _Job(path, "prefetch")))

    def search(self, surname, rescan_if_missing=False):
        """(exact, similar) for *surname*. Uses the index in memory: instant."""
        if self.entries is None:
            self.refresh(wait=True)
        if self.error:
            raise FileNotFoundError(self.error)
        exact, similar = match_index(self.entries, surname)
        if rescan_if_missing and not exact and time.time() - self.scanned_at > 2:
            self.refresh(wait=True)  # maybe the document was added a moment ago
            if self.error:
                raise FileNotFoundError(self.error)
            exact, similar = match_index(self.entries, surname)
        return exact, similar

    def has_doc_files(self):
        return any(p.suffix.casefold() == ".doc" for _n, p in (self.entries or []))

    # ------------------------------------------------------------ the texts
    def _stat(self, path):
        try:
            st = os.stat(path)
            return st.st_mtime, st.st_size
        except OSError:
            return None

    def _cached(self, path):
        hit, stat = self._cache.get(str(path)), self._stat(path)
        if hit and stat and hit[:2] == stat:
            return hit
        return None

    def warm_word(self):
        """Start the hidden Word ahead of time when the folder has old .doc files."""
        if os.name == "nt" and self.has_doc_files():
            self._jobs.put((0, next(self._seq), _Job(kind="warm")))

    def request(self, path):
        """Ask for the aanhef of *path*; returns a job whose .done is set when ready."""
        job = _Job(path)
        hit = self._cached(path)
        if hit:
            job.text, job.error = hit[2], hit[3]
            job.done.set()
        else:
            self._jobs.put((0, next(self._seq), job))
        return job

    def _work(self):
        word = WordReader()
        try:
            while True:
                try:
                    _prio, _seq, job = self._jobs.get(timeout=30)
                except queue.Empty:
                    word.quit_if_idle(WORD_IDLE_SECONDS)
                    continue
                if job.kind == "stop":
                    break
                if job.kind == "warm":
                    if word.word is None:
                        word.warm()
                    continue
                hit = self._cached(job.path)
                if not hit:
                    stat = self._stat(job.path)
                    try:
                        text, error = extract_block(self.block, job.path, word), None
                    except Exception as exc:
                        text, error = None, str(exc)
                    hit = (*(stat or (0, 0)), text, error)
                    if stat:
                        self._cache[str(job.path)] = hit
                    if job.kind == "prefetch":
                        time.sleep(0.005)  # stay light in the background
                job.text, job.error = hit[2], hit[3]
                job.done.set()
        finally:
            word.quit()

    def close(self):
        self._jobs.put((-1, next(self._seq), _Job(kind="stop")))
        self._worker.join(5)
