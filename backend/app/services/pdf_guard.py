"""Hard limits applied *inside* the PDF library while it reads a file.

Why this exists: checking sizes after pdfminer has unpacked a stream or drawn a
page is too late; the memory or CPU is already spent. So we cap the work at the
points where pdfminer does it:

1. Unpacking. Every compressed stream in a PDF (page content, fonts, images,
   object streams, cross-reference streams) is decoded in
   `pdfminer.pdftypes.PDFStream.decode`, which calls `zlib.decompress` with no size
   limit. We swap that module's `zlib` for a capped version: data is unpacked in
   pieces and reading stops once one document has unpacked MAX_UNPACKED_BYTES.
   LZW, RunLength and CCITT filters (old formats that can expand a lot, not used by
   modern text PDFs) are refused instead of decoded. pdfminer's fallback for damaged
   zlib data (which re-copies its output for every input byte, so it is very slow on
   large data) is replaced: damaged streams are read as empty.
2. Drawing. A page can reuse "form XObjects" (embedded mini-pages) many times, even
   nested, so a tiny file can produce billions of drawing steps. We count characters,
   XObject uses, and the size of every XObject each time it is used, and stop past
   MAX_CHARS, MAX_XOBJECTS or MAX_DRAWN_BYTES.

Limits are counted per document read (a thread-local budget), because requests run
in worker threads. The patches are installed once, when this module is imported;
OriginIQ is the only user of pdfminer in this process.
"""

import threading
import zlib
from contextlib import contextmanager
from typing import Any

from pdfminer import converter, pdfinterp, pdftypes
from pdfminer.psparser import literal_name

MAX_UNPACKED_BYTES = 50 * 1024 * 1024
MAX_CHARS = 50 * 50_000  # MAX_PAGES x MAX_CHARS_PER_PAGE
MAX_XOBJECTS = 2_000
MAX_DRAWN_BYTES = 50 * 1024 * 1024  # XObject content interpreted, counted on every use
PIECE = 64 * 1024


class PdfLimitExceeded(BaseException):  # noqa: N818 (reads better as a sentence)
    """Raised inside pdfminer when a limit is passed.

    Deliberately a BaseException, not an Exception: pdfminer and pdfplumber catch
    `Exception` in places to skip broken parts of a file, and this must not be
    skipped. read_pdf_text catches it and turns it into a normal PdfError.
    """


_state = threading.local()


class _Budget:
    def __init__(self) -> None:
        self.unpacked = 0
        self.chars = 0
        self.xobjects = 0
        self.drawn = 0

    def add_unpacked(self, n: int) -> None:
        self.unpacked += n
        if self.unpacked > MAX_UNPACKED_BYTES:
            raise PdfLimitExceeded("The PDF is too large when unpacked.")


def _budget() -> _Budget:
    budget = getattr(_state, "budget", None)
    if budget is None:  # pdfminer used outside read_pdf_text: still limited
        budget = _state.budget = _Budget()
    return budget


@contextmanager
def limits():
    """Give one document read its own fresh budget."""
    _state.budget = _Budget()
    try:
        yield
    finally:
        _state.budget = None


# ---------------------------------------------------------------- 1. unpacking


class _CappedDecompressObj:
    """zlib.decompressobj() whose output counts against the document's budget."""

    def __init__(self) -> None:
        self._inner = zlib.decompressobj()

    def decompress(self, data: bytes, max_length: int = 0) -> bytes:
        out = self._inner.decompress(data, max_length)
        _budget().add_unpacked(len(out))
        return out

    def __getattr__(self, name: str) -> Any:  # eof, unused_data, flush, ...
        return getattr(self._inner, name)


def _capped_decompress(data: bytes, *_args: Any, **_kwargs: Any) -> bytes:
    """Same result as zlib.decompress(data), but unpacked in capped pieces."""
    unpacker = zlib.decompressobj()
    budget = _budget()
    pieces = []
    pending = data
    while pending and not unpacker.eof:
        room = MAX_UNPACKED_BYTES - budget.unpacked + 1  # at most 1 byte over the limit
        out = unpacker.decompress(pending, min(PIECE, room))
        budget.add_unpacked(len(out))
        pieces.append(out)
        pending = unpacker.unconsumed_tail
    if not unpacker.eof:
        # zlib.decompress raises on a truncated stream; keep that behaviour, because
        # pdfminer relies on it to try its "corrupted data" fallback.
        raise zlib.error("Error -5 while decompressing data: incomplete or truncated stream")
    return b"".join(pieces)


def _no_corrupted_fallback(data: bytes) -> bytes:
    """Replacement for pdfminer's decompress_corrupted: damaged zlib data is not repaired.

    Raising zlib.error makes pdfminer treat the stream as empty, which is safe.
    """
    raise zlib.error("damaged compressed data is not repaired")


class _CappedZlib:
    error = zlib.error
    decompress = staticmethod(_capped_decompress)
    decompressobj = _CappedDecompressObj


def _refuse_filter(name: str):
    def refuse(*_args: Any, **_kwargs: Any) -> bytes:
        raise PdfLimitExceeded(f"PDFs using the {name} filter are not supported.")

    return refuse


# ---------------------------------------------------------------- 2. drawing

_original_render_char = converter.PDFLayoutAnalyzer.render_char
_original_do_do = pdfinterp.PDFPageInterpreter.do_Do


def _counted_render_char(self, *args: Any, **kwargs: Any) -> float:
    budget = _budget()
    budget.chars += 1
    if budget.chars > MAX_CHARS:
        raise PdfLimitExceeded("The PDF has too much text.")
    return _original_render_char(self, *args, **kwargs)


def _counted_do_do(self, xobjid_arg: Any) -> None:
    # Same parameters as the original: pdfminer reads the method's argument count
    # to decide how many operands to pass, so *args would break it.
    budget = _budget()
    budget.xobjects += 1
    if budget.xobjects > MAX_XOBJECTS:
        raise PdfLimitExceeded("The PDF reuses embedded objects too many times.")
    try:
        xobj = pdftypes.resolve1(self.xobjmap.get(literal_name(xobjid_arg)))
        size = len(xobj.get_data()) if isinstance(xobj, pdftypes.PDFStream) else 0
    except Exception:  # an unreadable XObject: let pdfminer handle it as usual
        size = 0
    budget.drawn += size
    if budget.drawn > MAX_DRAWN_BYTES:
        raise PdfLimitExceeded("The PDF reuses embedded objects too many times.")
    return _original_do_do(self, xobjid_arg)


def install() -> None:
    pdftypes.zlib = _CappedZlib  # type: ignore[assignment]
    pdftypes.lzwdecode = _refuse_filter("LZW")
    pdftypes.rldecode = _refuse_filter("RunLength")
    pdftypes.ccittfaxdecode = _refuse_filter("CCITT fax")
    pdftypes.decompress_corrupted = _no_corrupted_fallback
    converter.PDFLayoutAnalyzer.render_char = _counted_render_char  # type: ignore[method-assign]
    pdfinterp.PDFPageInterpreter.do_Do = _counted_do_do  # type: ignore[method-assign]


install()
