"""Reading PDFs in a separate process with a timeout and memory cap (D-035)."""

import sys

import pytest

from app.config import get_settings
from app.services import pdf_text
from app.services.pdf_text import PdfError, read_pdf_text, read_pdf_text_in_child
from tests.pdf_factory import make_pdf

PAGES = ["Certificate of origin", "Page two text"]


def test_child_process_gives_the_same_text_as_inline():
    data = make_pdf(PAGES)
    child = read_pdf_text_in_child(data, timeout=60, memory_mb=0, max_parallel=1)
    assert child == pdf_text.read_pdf_text_inline(data)


def test_child_reports_pdf_errors_as_pdf_errors():
    with pytest.raises(PdfError, match="could not be read"):
        read_pdf_text_in_child(b"%PDF-1.4 broken", timeout=60, memory_mb=0, max_parallel=1)


def test_slow_parse_is_stopped_by_the_timeout():
    # Starting a fresh Python alone takes longer than 10 ms, so this always times out.
    with pytest.raises(PdfError, match="longer than"):
        read_pdf_text_in_child(make_pdf(PAGES), timeout=0.01, memory_mb=0, max_parallel=1)


def test_no_free_slot_means_busy(monkeypatch):
    monkeypatch.setattr(pdf_text, "WAIT_FOR_SLOT_SECONDS", 0.01)
    slots = pdf_text._child_slots(1)
    slots.acquire()
    try:
        with pytest.raises(PdfError, match="busy"):
            read_pdf_text_in_child(make_pdf(PAGES), timeout=60, memory_mb=0, max_parallel=1)
    finally:
        slots.release()


@pytest.mark.skipif(sys.platform == "win32", reason="memory caps need Linux/macOS")
def test_memory_cap_turns_into_a_pdf_error():
    # 64 MB is less than Python plus pdfplumber need, so the child cannot finish.
    with pytest.raises(PdfError):
        read_pdf_text_in_child(make_pdf(PAGES), timeout=60, memory_mb=64, max_parallel=1)


@pytest.mark.parametrize(
    ("isolation", "env", "expected"),
    [
        ("auto", "development", False),
        ("auto", "production", True),
        ("inline", "production", False),
        ("process", "development", True),
    ],
)
def test_isolation_setting(monkeypatch, isolation, env, expected):
    settings = get_settings()
    monkeypatch.setattr(settings, "pdf_isolation", isolation)
    monkeypatch.setattr(settings, "app_env", env)
    assert settings.pdf_in_process is expected


def test_read_pdf_text_uses_the_child_when_configured(monkeypatch):
    calls = []
    monkeypatch.setattr(get_settings(), "pdf_isolation", "process")
    monkeypatch.setattr(
        pdf_text, "read_pdf_text_in_child", lambda data, **kw: calls.append(kw) or "child"
    )
    assert read_pdf_text(make_pdf(PAGES)) == "child"
    assert calls[0]["timeout"] == get_settings().pdf_timeout_seconds
