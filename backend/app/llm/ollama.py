"""Adapter for a local Ollama server (https://ollama.com), using only the standard library.

Off by default: the owner's laptop (5.8 GB RAM) cannot run a good model (D-008).
Local, so no data leaves the machine and the cost is 0. Ollama's /api/chat accepts a
JSON schema in "format", which makes small models far more likely to answer in the
right shape; the answer is still validated afterwards like any other.
"""

import json
import urllib.error
import urllib.request

from app.llm.client import LLMError, LLMReply


class OllamaClient:
    provider = "ollama"
    available = True
    unavailable_reason = None

    def __init__(self, base_url: str, model: str, timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def complete(self, system: str, user: str, json_schema: dict | None = None) -> LLMReply:
        body = {
            "model": self.model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "options": {"temperature": 0},  # same evidence -> as stable an answer as possible
        }
        if json_schema is not None:
            body["format"] = json_schema
        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:  # noqa: S310
                data = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise LLMError(f"Ollama did not answer: {exc}") from exc
        try:
            text = data["message"]["content"]
        except (KeyError, TypeError) as exc:
            raise LLMError("Ollama reply had no message content.") from exc
        return LLMReply(
            text=text, tokens_in=data.get("prompt_eval_count"), tokens_out=data.get("eval_count")
        )
