"""Build small PDFs in memory for tests (reportlab is a dev-only dependency)."""

import io

from reportlab.lib import pdfencrypt
from reportlab.pdfgen.canvas import Canvas


def make_pdf(pages: list[list[str]], password: str | None = None) -> bytes:
    """One list of text lines per page. An empty list makes a page with no text."""
    buffer = io.BytesIO()
    encrypt = pdfencrypt.StandardEncryption(password) if password else None
    canvas = Canvas(buffer, invariant=1, encrypt=encrypt)
    for lines in pages:
        y = 780
        for line in lines:
            canvas.drawString(56, y, line)
            y -= 18
        canvas.showPage()
    canvas.save()
    return buffer.getvalue()
