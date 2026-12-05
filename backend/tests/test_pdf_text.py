"""Unit tests for reading PDF text safely (no database)."""

import zlib

import pytest

from app.services import pdf_guard, pdf_text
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


# ---------------------------------------------------------------- bombs (pdf_guard)


def raw_pdf(content: bytes, filters: str, eol: bytes = b"\n", resources: bytes = b"") -> bytes:
    """A minimal hand-made one-page PDF whose page content is `content` (already encoded)."""
    return (
        b"%PDF-1.4\n"
        b"1 0 obj <</Type/Catalog/Pages 2 0 R>> endobj\n"
        b"2 0 obj <</Type/Pages/Kids[3 0 R]/Count 1>> endobj\n"
        b"3 0 obj <</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R"
        + resources
        + b">> endobj\n"
        + b"4 0 obj <</Length %d/Filter%s>> stream" % (len(content), filters.encode())
        + eol
        + content
        + b"\nendstream endobj\ntrailer <</Root 1 0 R>>\n%%EOF\n"
    )


@pytest.fixture
def small_unpack_limit(monkeypatch):
    monkeypatch.setattr(pdf_guard, "MAX_UNPACKED_BYTES", 1024 * 1024)


ZEROS_2MB = zlib.compress(b" " * 2 * 1024 * 1024)  # ~2 KB packed, 2 MB unpacked


def test_rejects_decompression_bomb(small_unpack_limit):
    with pytest.raises(PdfError, match="too large when unpacked"):
        read_pdf_text(raw_pdf(ZEROS_2MB, "/FlateDecode"))


def test_bomb_after_a_bare_carriage_return_is_still_caught(small_unpack_limit):
    # A pre-scan that guesses stream starts would miss "stream\r"; the guard does not guess.
    with pytest.raises(PdfError, match="too large when unpacked"):
        read_pdf_text(raw_pdf(ZEROS_2MB, "/FlateDecode", eol=b"\r"))


def test_bomb_hidden_behind_a_filter_chain_is_still_caught(small_unpack_limit):
    hexed = ZEROS_2MB.hex().encode() + b">"
    with pytest.raises(PdfError, match="too large when unpacked"):
        read_pdf_text(raw_pdf(hexed, "[/ASCIIHexDecode/FlateDecode]"))


def test_lzw_filter_is_refused():
    with pytest.raises(PdfError, match="LZW"):
        read_pdf_text(raw_pdf(b"\x80\x0b\x60\x50\x22\x0c\x0c\x85\x01", "/LZWDecode"))


def test_repeated_embedded_objects_are_capped(monkeypatch):
    monkeypatch.setattr(pdf_guard, "MAX_XOBJECTS", 10)
    form = (
        b"5 0 obj <</Type/XObject/Subtype/Form/BBox[0 0 10 10]/Length 0>> stream\n"
        b"\nendstream endobj\n"
    )
    content = b"/X0 Do " * 50
    pdf = raw_pdf(content, "[]", resources=b"/Resources<</XObject<</X0 5 0 R>>>>")
    pdf = pdf.replace(b"trailer", form + b"trailer")
    with pytest.raises(PdfError, match="embedded objects"):
        read_pdf_text(pdf)


def test_drawn_characters_are_capped(monkeypatch):
    monkeypatch.setattr(pdf_guard, "MAX_CHARS", 10)
    with pytest.raises(PdfError, match="too much text"):
        read_pdf_text(make_pdf([["more than ten characters"]]))


def test_limits_are_per_document():
    # Reading several documents in a row must not use up one shared budget.
    for _ in range(3):
        assert read_pdf_text(make_pdf([["hello"]])).pages == ["hello"]


def test_large_embedded_object_reused_is_capped(monkeypatch):
    # Few uses, but each use re-draws a big XObject: counted by size, not just by uses.
    monkeypatch.setattr(pdf_guard, "MAX_DRAWN_BYTES", 10_000)
    body = b"0 0 m 1 1 l S\n" * 500  # ~7 KB of drawing commands
    form = b"5 0 obj <</Type/XObject/Subtype/Form/BBox[0 0 10 10]/Length %d>> stream\n" % len(body)
    content = b"/X0 Do " * 3
    pdf = raw_pdf(content, "[]", resources=b"/Resources<</XObject<</X0 5 0 R>>>>")
    pdf = pdf.replace(b"trailer", form + body + b"\nendstream endobj\ntrailer")
    with pytest.raises(PdfError, match="embedded objects"):
        read_pdf_text(pdf)


def test_damaged_compressed_data_is_read_as_empty_not_repaired():
    damaged = zlib.compress(b"BT /F1 12 Tf (x) Tj ET" * 1000)[:-8]  # cut off the end
    text = read_pdf_text(raw_pdf(damaged, "/FlateDecode"))
    assert text.pages == [""]
