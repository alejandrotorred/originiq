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

Not covered: there is no wall-clock timeout and no separate process with its own
memory limit. That is needed before strangers can upload files (Stage 8).
"""

import io
import logging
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
