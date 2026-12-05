"""Unit tests for reading PDF text safely (no database)."""

import zlib

import pytest

from app.services import pdf_text
from app.services.pdf_text import PdfError, read_pdf_text
from tests.pdf_factory import make_pdf


def test_reads_text_page_by_page():
    text = read_pdf_text(make_pdf([["Page one"], ["Page two", "second line"]]))
    assert text.pages == ["Page one", "Page two\nsecond line"]
    assert text.has_text


def test_page_without_text_is_kept_as_empty():
    text = read_pdf_text(make_pdf([[]]))
    assert text.pages == [""]
    assert not text.has_text


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"", "empty"),
        (b"PK\x03\x04 a zip file renamed to .pdf", "not a PDF"),
        (b"%PDF-1.4 this is not really a pdf", "could not be read"),
    ],
)
def test_rejects_bad_files(data, message):
    with pytest.raises(PdfError, match=message):
        read_pdf_text(data)


def test_rejects_password_protected_pdf():
    with pytest.raises(PdfError, match="Password-protected"):
        read_pdf_text(make_pdf([["secret"]], password="pw"))


def test_rejects_too_large_file(monkeypatch):
    monkeypatch.setattr(pdf_text, "MAX_PDF_BYTES", 100)
    with pytest.raises(PdfError, match="larger than"):
        read_pdf_text(make_pdf([["x"]]))


def test_rejects_too_many_pages(monkeypatch):
    monkeypatch.setattr(pdf_text, "MAX_PAGES", 2)
    with pytest.raises(PdfError, match="more than 2 pages"):
        read_pdf_text(make_pdf([["a"], ["b"], ["c"]]))


def test_rejects_too_much_text_on_a_page(monkeypatch):
    monkeypatch.setattr(pdf_text, "MAX_CHARS_PER_PAGE", 5)
    with pytest.raises(PdfError, match="more than 5 characters"):
        read_pdf_text(make_pdf([["more than five"]]))


def test_rejects_decompression_bomb(monkeypatch):
    # 2 MB of zeros compresses to ~2 KB; the real limit is 200 MB, lowered here.
    monkeypatch.setattr(pdf_text, "MAX_UNPACKED_BYTES", 1024 * 1024)
    bomb = zlib.compress(b"\0" * 2 * 1024 * 1024)
    data = b"%PDF-1.4\n1 0 obj <</Filter /FlateDecode>> stream\n" + bomb + b"\nendstream\n"
    with pytest.raises(PdfError, match="too large when unpacked"):
        read_pdf_text(data)


def test_bomb_split_over_many_streams_is_also_counted(monkeypatch):
    monkeypatch.setattr(pdf_text, "MAX_UNPACKED_BYTES", 1024 * 1024)
    part = b"stream\n" + zlib.compress(b"\0" * 300 * 1024) + b"\nendstream\n"
    with pytest.raises(PdfError, match="too large when unpacked"):
        read_pdf_text(b"%PDF-1.4\n" + part * 4)


def test_normal_pdf_passes_the_unpacked_size_check():
    pdf_text.check_unpacked_size(make_pdf([["hello"]] * 3))
