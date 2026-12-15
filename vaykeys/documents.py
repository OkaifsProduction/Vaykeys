"""Literal text extraction from documents the user already has.

A *document block* ("documentblok") describes which piece of text to take:
  - folder       the only folder that is searched (subfolders included)
  - start_text   the text the fragment begins with
  - end_text     the text the fragment ends with (optional)
  - until_period if set, the fragment continues up to and including the first
                 period after end_text (e.g. "Vrederechter te Gent.")

The text is returned exactly as it appears in the document: no rewriting,
spelling correction or additions.
"""
import os
import re
import time
from pathlib import Path

SUPPORTED = {".doc", ".docx", ".docm", ".txt"}

DEFAULT_FOLDER = str(Path.home() / "Documents" / "MIA" / "1voorlopig bewind")

# The aanhef: from "Ik ben de bewindvoerder" up to and including the period
# after "Vrederechter te <plaats>".
AANHEF = {
    "name": "Aanhef invoegen",
    "folder": DEFAULT_FOLDER,
    "start_text": "Ik ben de bewindvoerder",
    "end_text": "Vrederechter te",
    "until_period": True,
    "prefer_id": True,
}


def _surname_of(path):
    """'VERMEULEN id.doc' -> 'vermeulen'; 'Van den Berg_ID.docx' -> 'van den berg'. None if no 'id' at the end."""
    stem = _normalise(Path(path).stem.replace("_", " "))
    m = re.fullmatch(r"(.+?)\s+id", stem)
    return m.group(1).strip() if m else None


def scan_folder(folder):
    """Walk *folder* once (read-only) -> (id_entries, total).

    id_entries: [(surname, Path)] for every ID document; total: all supported documents.
    """
    folder = Path(folder).expanduser()
    if not folder.is_dir():
        raise FileNotFoundError(f"De map bestaat niet:\n{folder}")
    entries, total = [], 0
    for root, _dirs, files in os.walk(folder, onerror=lambda _e: None):
        for name in files:
            if name.startswith("~$") or os.path.splitext(name)[1].casefold() not in SUPPORTED:
                continue
            total += 1
            surname = _surname_of(name)
            if surname is not None:
                entries.append((surname, Path(root) / name))
    return entries, total


def match_index(entries, surname: str):
    """(exact, similar) from a scanned index; see find_id_documents."""
    query = _normalise((surname or "").replace("_", " "))
    if not query:
        return [], []
    exact, similar = [], []
    for name, path in entries:
        if name == query:
            exact.append(path)
        elif query in name or name in query:
            similar.append(path)
    key = lambda p: (str(p.parent).casefold(), p.suffix.casefold() != ".docx", p.name.casefold())
    return sorted(exact, key=key), sorted(similar, key=lambda p: p.name.casefold())


def find_id_documents(folder, surname: str):
    """Documents are always named '<achternaam> id'.

    Returns (exact, similar):
      exact   files named exactly '<surname> id' (any case, .doc/.docx/.docm/.txt, any subfolder)
      similar other ID documents whose surname contains what was typed (for typos / partial names)
    """
    if not _normalise((surname or "").replace("_", " ")):
        return [], []
    entries, _total = scan_folder(folder)
    return match_index(entries, surname)


def count_documents(folder):
    """(all Word/txt documents, of which ID documents) in *folder*; None if it does not exist."""
    try:
        entries, total = scan_folder(folder)
    except FileNotFoundError:
        return None
    return total, len(entries)


def _normalise(value: str) -> str:
    return " ".join(value.casefold().split())


def find_documents(folder, query_text: str, prefer_id: bool = True):
    """Find documents in *folder* whose file name matches *query_text*."""
    folder = Path(folder).expanduser()
    query = _normalise(query_text)
    if not query:
        return []
    if not folder.exists():
        raise FileNotFoundError(f"De map bestaat niet:\n{folder}")
    tokens = [t for t in query.split() if len(t) >= 3]

    matches = []
    for path in folder.rglob("*"):
        if not path.is_file() or path.suffix.casefold() not in SUPPORTED:
            continue
        if path.name.startswith("~$"):  # Word lock/temp files
            continue
        stem = _normalise(path.stem)
        if query in stem or any(t in stem for t in tokens):
            matches.append(path)

    def rank(path):
        stem = _normalise(path.stem)
        identity = 0 if (prefer_id and _ID_RE.search(stem)) else 1
        exact = 0 if stem == query else 1
        starts = 0 if stem.startswith(query) else 1
        return (identity, exact, starts, path.name.casefold())

    return sorted(matches, key=rank)


_ID_RE = re.compile(r"(^|[^a-z0-9])id([^a-z0-9]|$)")


def is_identity_document(path) -> bool:
    """'VERMEULEN id.doc', 'Vermeulen_ID.docx', 'ID Vermeulen.doc' -> True."""
    return bool(_ID_RE.search(_normalise(Path(path).stem)))


def extract_between(text: str, start_text: str, end_text: str = "", until_period: bool = True) -> str:
    start_text = (start_text or "").strip()
    if not start_text:
        raise ValueError("Er is geen begintekst ingesteld voor dit documentblok.")
    start_pat = r"\s+".join(map(re.escape, start_text.split()))
    if end_text and end_text.strip():
        end_pat = r"\s+".join(map(re.escape, end_text.strip().split()))
        tail = r"[^.\r\n]*\." if until_period else ""
        pattern = start_pat + r"[\s\S]*?" + end_pat + tail
        hint = f"van '{start_text}' tot '{end_text}{' … .' if until_period else ''}'"
    elif until_period:
        pattern = start_pat + r"[^.]*\."
        hint = f"van '{start_text}' tot de eerstvolgende punt"
    else:
        pattern = start_pat + r"[^\r\n]*"
        hint = f"van '{start_text}' tot het einde van de alinea"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"In dit document staat geen tekst {hint}.")
    return match.group(0)


class WordReader:
    """One hidden Microsoft Word, kept open between reads of old .doc files.

    Starting Word takes seconds; reusing it makes every next .doc almost instant.
    Documents are opened read-only and closed without saving. Word is closed
    again after a while without use, and when Vaykeys stops.
    """

    def __init__(self):
        self.word = None
        self.last_used = 0.0
        self._com = False

    def _start(self):
        import win32com.client
        if not self._com:
            import pythoncom
            pythoncom.CoInitialize()
            self._com = True
        if self.word is None:
            self.word = win32com.client.DispatchEx("Word.Application")
            self.word.Visible = False
            self.word.DisplayAlerts = 0
        self.last_used = time.time()

    def warm(self):
        try:
            self._start()
        except Exception:
            self.quit()

    def read(self, doc_path) -> str:
        try:
            import win32com.client  # noqa: F401
        except ImportError as exc:
            raise RuntimeError("Voor oude .doc-bestanden zijn Microsoft Word en pywin32 nodig.") from exc
        last_error = None
        for _attempt in range(2):  # Word may have been closed in the meantime: start it once more
            document = None
            try:
                self._start()
                document = self.word.Documents.Open(str(Path(doc_path).resolve()), ReadOnly=True,
                                                    AddToRecentFiles=False, ConfirmConversions=False,
                                                    Visible=False)
                text = document.Content.Text
                self.last_used = time.time()
                return text
            except Exception as exc:
                last_error = exc
                if document is None:
                    self.quit()
                else:
                    break
            finally:
                if document is not None:
                    try:
                        document.Close(SaveChanges=0)
                    except Exception:
                        pass
        raise RuntimeError(f"Word kon het .doc-bestand niet openen: {last_error}")

    def quit_if_idle(self, seconds):
        if self.word is not None and time.time() - self.last_used > seconds:
            self.quit()

    def quit(self):
        if self.word is not None:
            try:
                self.word.Quit(SaveChanges=0)
            except Exception:
                pass
            self.word = None


def read_document_text(doc_path, word_reader=None) -> str:
    doc_path = Path(doc_path)
    suffix = doc_path.suffix.casefold()
    if suffix == ".txt":
        for enc in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                return doc_path.read_text(encoding=enc)
            except UnicodeDecodeError:
                continue
    if suffix in {".docx", ".docm"}:
        from docx import Document
        doc = Document(str(doc_path))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    parts.extend(p.text for p in cell.paragraphs)
        return "\n".join(parts)
    if suffix == ".doc" and word_reader is not None:
        return word_reader.read(doc_path)
    if suffix == ".doc":
        # Legacy .doc: read through installed Microsoft Word, read-only, never saved.
        try:
            import win32com.client
        except ImportError as exc:
            raise RuntimeError("Voor oude .doc-bestanden zijn Microsoft Word en pywin32 nodig.") from exc
        word = document = None
        try:
            word = win32com.client.DispatchEx("Word.Application")
            word.Visible = False
            word.DisplayAlerts = 0
            document = word.Documents.Open(str(doc_path.resolve()), ReadOnly=True,
                                           AddToRecentFiles=False, ConfirmConversions=False, Visible=False)
            return document.Content.Text
        except Exception as exc:
            raise RuntimeError(f"Word kon het .doc-bestand niet openen: {exc}") from exc
        finally:
            if document is not None:
                document.Close(SaveChanges=0)
            if word is not None:
                word.Quit()
    raise ValueError(f"Bestandstype wordt niet ondersteund: {suffix}")


def extract_block(block: dict, doc_path, word_reader=None) -> str:
    text = read_document_text(doc_path, word_reader)
    return extract_between(text, block.get("start_text", ""), block.get("end_text", ""),
                           bool(block.get("until_period", True)))
