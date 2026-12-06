"""The LLM layer: client selection, the Ollama adapter, and the validate-retry loop."""

import io
import json
import urllib.error

import pytest
from pydantic import BaseModel

from app.config import Settings
from app.llm import ollama
from app.llm.client import LLMError, NoLLM, get_llm_client
from app.llm.ollama import OllamaClient
from app.llm.structured import generate_structured, strip_fences
from tests.llm_fakes import ScriptedLLM


class Answer(BaseModel):
    word: str


def test_default_is_no_llm_and_it_refuses_to_answer():
    client = get_llm_client(Settings(llm_provider="none"))
    assert isinstance(client, NoLLM) and not client.available
    with pytest.raises(LLMError):
        client.complete("s", "u")


def test_unknown_provider_falls_back_to_no_llm_with_a_reason():
    client = get_llm_client(Settings(llm_provider="magic"))
    assert not client.available and "magic" in client.unavailable_reason


def test_ollama_provider_builds_the_adapter_from_settings():
    client = get_llm_client(
        Settings(llm_provider="ollama", ollama_base_url="http://127.0.0.1:9/", ollama_model="m")
    )
    assert isinstance(client, OllamaClient)
    assert (client.base_url, client.model, client.available) == ("http://127.0.0.1:9", "m", True)


def test_strip_fences():
    assert strip_fences('```json\n{"word": "a"}\n```') == '{"word": "a"}'
    assert strip_fences(' {"word": "a"} ') == '{"word": "a"}'


def test_valid_first_answer_is_accepted():
    result = generate_structured(ScriptedLLM('{"word": "hi"}'), "s", "u", Answer)
    assert result.ok and result.value == Answer(word="hi")
    assert (result.attempts, result.tokens_in, result.tokens_out) == (1, 100, 20)


def test_invalid_json_is_retried_with_the_reason():
    llm = ScriptedLLM("not json", '{"word": "hi"}')
    result = generate_structured(llm, "s", "u", Answer)
    assert result.ok and result.attempts == 2 and result.tokens_in == 200
    assert "previous answer was rejected" in llm.calls[1]["user"]


def test_extra_check_failure_twice_gives_up():
    def check(a: Answer) -> list[str]:
        return [] if a.word == "ok" else [f"bad word {a.word}"]

    result = generate_structured(ScriptedLLM('{"word": "no"}'), "s", "u", Answer, check)
    assert not result.ok and result.attempts == 2
    assert result.errors == ["bad word no", "bad word no"]


def test_provider_error_stops_at_once():
    result = generate_structured(ScriptedLLM(LLMError("down")), "s", "u", Answer)
    assert not result.ok and result.attempts == 1 and result.errors == ["down"]


class _FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_ollama_adapter_sends_schema_and_reads_tokens(monkeypatch):
    sent = {}

    def fake_urlopen(request, timeout):
        sent["url"], sent["body"] = request.full_url, json.loads(request.data)
        reply = {"message": {"content": '{"word": "x"}'}, "prompt_eval_count": 7, "eval_count": 3}
        return _FakeResponse(json.dumps(reply).encode())

    monkeypatch.setattr(ollama.urllib.request, "urlopen", fake_urlopen)
    reply = OllamaClient("http://127.0.0.1:11434", "m").complete("sys", "usr", {"type": "object"})
    assert sent["url"] == "http://127.0.0.1:11434/api/chat"
    assert sent["body"]["format"] == {"type": "object"}
    assert sent["body"]["options"]["temperature"] == 0
    assert (reply.text, reply.tokens_in, reply.tokens_out) == ('{"word": "x"}', 7, 3)


def test_ollama_adapter_turns_network_errors_into_llm_error(monkeypatch):
    def fake_urlopen(request, timeout):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(ollama.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(LLMError, match="connection refused"):
        OllamaClient("http://127.0.0.1:11434", "m").complete("s", "u")


def test_ollama_adapter_rejects_a_reply_without_content(monkeypatch):
    monkeypatch.setattr(
        ollama.urllib.request, "urlopen", lambda r, timeout: _FakeResponse(b'{"done": true}')
    )
    with pytest.raises(LLMError):
        OllamaClient("http://127.0.0.1:11434", "m").complete("s", "u")
