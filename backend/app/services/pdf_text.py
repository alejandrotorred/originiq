"""Read the text of an uploaded PDF, page by page (no database, no business rules).

This is the only module that imports the PDF library (pdfplumber, MIT licence; see
DECISIONS D-006), together with pdf_guard.py, which limits the library's work.

Safety notes:
- The file must start with the PDF signature "%PDF-"; the file name is not trusted.
- File size and page-count limits are checked before any page is read.
- While pdfminer reads the file, pdf_guard caps how much data it may unpack, how
  many characters it may draw and how often embedded objects may be reused, so a
  small "bomb" file cannot use up memory or CPU (see pdf_guard.py).
- Encrypted (password-protected) PDFs are refused.
- pdfplumber only reads text and positions. It never runs JavaScript, opens links
  or extracts embedded files.
- The text is untrusted: callers store and show it, never execute or obey it.

Separate process (D-035): outside development, read_pdf_text runs the parse in a
fresh child process with a wall-clock timeout and, on Linux/macOS, a memory cap.
If the child takes too long it is killed; if it runs out of memory or crashes, the
upload fails with a normal PdfError and the server keeps running. At most
PDF_MAX_PARALLEL children run at once, so a burst of uploads cannot exhaust RAM.
"""

import io
import logging
import multiprocessing
import sys
import threading
from dataclasses import dataclass

import pdfplumber

from app.services import pdf_guard

MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_PAGES = 50
MAX_CHARS_PER_PAGE = 50_000
PDF_SIGNATURE = b"%PDF-"

# pdfminer logs a warning for every small oddity in a file; keep the console quiet.
logging.getLogger("pdfminer").setLevel(logging.ERROR)


class PdfError(ValueError):
    """The file cannot be read as a PDF. The message is safe to show."""


@dataclass(frozen=True)
class PdfText:
    pages: list[str]  # pages[0] is page 1

    @property
    def has_text(self) -> bool:
        return any(page.strip() for page in self.pages)


def check_pdf_bytes(data: bytes) -> None:
    if len(data) == 0:
        raise PdfError("The file is empty.")
    if len(data) > MAX_PDF_BYTES:
        raise PdfError(f"The file is larger than {MAX_PDF_BYTES // (1024 * 1024)} MB.")
    # The signature may follow a few junk bytes; the PDF spec allows it in the first 1 KB.
    if PDF_SIGNATURE not in data[:1024]:
        raise PdfError("The file is not a PDF.")


def _read_pages(data: bytes) -> list[str]:
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        if len(pdf.pages) > MAX_PAGES:
            raise PdfError(f"The PDF has more than {MAX_PAGES} pages.")
        if len(pdf.pages) == 0:
            raise PdfError("The PDF has no pages.")
        pages = []
        for page in pdf.pages:
            if len(page.chars) > MAX_CHARS_PER_PAGE:  # count before building the string
                raise PdfError(f"A page has more than {MAX_CHARS_PER_PAGE} characters.")
            pages.append(page.extract_text() or "")
            page.close()  # free the parsed layout of this page before the next one
        return pages


def read_pdf_text(data: bytes) -> PdfText:
    """Read every page's text. Uses a child process when the settings say so."""
    from app.config import get_settings

    settings = get_settings()
    check_pdf_bytes(data)
    if not settings.pdf_in_process:
        return read_pdf_text_inline(data)
    return read_pdf_text_in_child(
        data,
        timeout=settings.pdf_timeout_seconds,
        memory_mb=settings.pdf_memory_mb,
        max_parallel=settings.pdf_max_parallel,
    )


def read_pdf_text_inline(data: bytes) -> PdfText:
    check_pdf_bytes(data)
    try:
        with pdf_guard.limits():
            return PdfText(pages=_read_pages(data))
    except pdf_guard.PdfLimitExceeded as exc:
        raise PdfError(str(exc)) from None
    except PdfError:
        raise
    except Exception as exc:
        # pdfplumber wraps pdfminer errors (broken file, encryption, bad fonts) in one
        # exception type; the wrapped error's class name tells which case it was.
        names = " ".join(type(x).__name__ for x in (exc, *exc.args))
        if "Password" in names or "Encrypt" in names:
            raise PdfError("Password-protected PDFs are not supported.") from exc
        raise PdfError("The PDF could not be read.") from exc


# ------------------------------------------------------------------ child process

_slots_lock = threading.Lock()
_slots: threading.BoundedSemaphore | None = None
_slots_size = 0
WAIT_FOR_SLOT_SECONDS = 10


def _child_slots(max_parallel: int) -> threading.BoundedSemaphore:
    global _slots, _slots_size
    with _slots_lock:
        if _slots is None or _slots_size != max_parallel:
            _slots, _slots_size = threading.BoundedSemaphore(max_parallel), max_parallel
        return _slots


def _child_main(conn, data: bytes, memory_mb: int) -> None:
    """Runs in the child: cap memory, parse, send back ("ok", pages) or ("error", text)."""
    try:
        if memory_mb > 0 and sys.platform != "win32":
            import resource  # Linux/macOS only

            limit = memory_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        conn.send(("ok", read_pdf_text_inline(data).pages))
    except PdfError as exc:
        conn.send(("error", str(exc)))
    except MemoryError:
        conn.send(("error", "The PDF needs too much memory to read."))
    except BaseException:
        conn.send(("error", "The PDF could not be read."))
    finally:
        conn.close()


def read_pdf_text_in_child(
    data: bytes, timeout: float, memory_mb: int, max_parallel: int
) -> PdfText:
    slots = _child_slots(max_parallel)
    if not slots.acquire(timeout=WAIT_FOR_SLOT_SECONDS):
        raise PdfError("The server is busy reading other files. Please try again shortly.")
    # "spawn" starts a clean interpreter: no copied threads, locks or DB connections.
    ctx = multiprocessing.get_context("spawn")
    parent_conn, child_conn = ctx.Pipe(duplex=False)
    process = ctx.Process(target=_child_main, args=(child_conn, data, memory_mb), daemon=True)
    try:
        process.start()
        child_conn.close()  # the parent only reads
        if not parent_conn.poll(timeout):
            raise PdfError(f"Reading the PDF took longer than {timeout:g} seconds.")
        try:
            status, result = parent_conn.recv()
        except EOFError:  # the child died without answering (for example, killed by the OS)
            raise PdfError("The PDF could not be read.") from None
        if status != "ok":
            raise PdfError(result)
        return PdfText(pages=result)
    finally:
        if process.is_alive():
            process.kill()
        process.join(timeout=5)
        parent_conn.close()
        slots.release()
