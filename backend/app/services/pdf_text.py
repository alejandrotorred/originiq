"""Read the text of an uploaded PDF, page by page (no database, no business rules).

This is the only module that imports the PDF library (pdfplumber, MIT licence; see
DECISIONS D-006). Swapping the library means changing this one file.

Safety notes:
- The file must start with the PDF signature "%PDF-"; the file name is not trusted.
- Size, page and text limits stop huge files from filling memory.
- Decompression bombs: PDF content is usually zlib-compressed, so a 10 MB file
  could unpack to many GB. Before the PDF library opens the file, every
  compressed stream is unpacked in small pieces, counting bytes and keeping
  nothing, and the file is refused if the total passes MAX_UNPACKED_BYTES.
- Encrypted (password-protected) PDFs are refused.
- pdfplumber only reads text and positions. It never runs JavaScript, opens links
  or extracts embedded files.
- The text is untrusted: callers store and show it, never execute or obey it.
"""

import io
import logging
import re
import zlib
from dataclasses import dataclass

import pdfplumber

MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_PAGES = 50
MAX_CHARS_PER_PAGE = 50_000
MAX_UNPACKED_BYTES = 200 * 1024 * 1024
UNPACK_CHUNK = 64 * 1024
# Start of a stream's data: the keyword "stream" + end of line (not "endstream").
STREAM_START = re.compile(rb"(?<!end)stream\r?\n")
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


def _unpacked_size(view: memoryview, pos: int, budget: int) -> int:
    """Bytes a zlib stream starting at `pos` unpacks to, stopping once over `budget`.

    Input is fed 64 KB at a time and output is capped on every call, so memory
    stays small however large the stream claims to be. Data that is not zlib
    (images, fonts with other filters, or a false "stream" match) counts as 0.
    """
    unpacker = zlib.decompressobj()
    total = 0
    try:
        while not unpacker.eof and pos < len(view) and total <= budget:
            pending = view[pos : pos + UNPACK_CHUNK]
            pos += len(pending)
            while pending and not unpacker.eof and total <= budget:
                total += len(unpacker.decompress(pending, budget - total + 1))
                pending = unpacker.unconsumed_tail
    except zlib.error:
        return total
    return total


def check_unpacked_size(data: bytes) -> None:
    view = memoryview(data)
    total = 0
    for match in STREAM_START.finditer(data):
        total += _unpacked_size(view, match.end(), MAX_UNPACKED_BYTES - total)
        if total > MAX_UNPACKED_BYTES:
            raise PdfError("The PDF is too large when unpacked.")


def read_pdf_text(data: bytes) -> PdfText:
    check_pdf_bytes(data)
    check_unpacked_size(data)
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            if len(pdf.pages) > MAX_PAGES:
                raise PdfError(f"The PDF has more than {MAX_PAGES} pages.")
            if len(pdf.pages) == 0:
                raise PdfError("The PDF has no pages.")
            pages = []
            for page in pdf.pages:
                # Count characters before building the page text string.
                if len(page.chars) > MAX_CHARS_PER_PAGE:
                    raise PdfError(f"A page has more than {MAX_CHARS_PER_PAGE} characters.")
                text = page.extract_text() or ""
                if len(text) > MAX_CHARS_PER_PAGE:
                    raise PdfError(f"A page has more than {MAX_CHARS_PER_PAGE} characters.")
                pages.append(text)
                page.close()  # free the parsed layout of this page before the next one
            return PdfText(pages=pages)
    except PdfError:
        raise
    except Exception as exc:
        # pdfplumber wraps pdfminer errors (broken file, encryption, bad fonts) in one
        # exception type; the wrapped error's class name tells which case it was.
        names = " ".join(type(x).__name__ for x in (exc, *exc.args))
        if "Password" in names or "Encrypt" in names:
            raise PdfError("Password-protected PDFs are not supported.") from exc
        raise PdfError("The PDF could not be read.") from exc
