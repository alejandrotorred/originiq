"""A fake LLM for tests: replays scripted answers, records what it was asked.

Each scripted answer is a string (returned as the model's text), an exception
(raised, like a provider that is down), or a function (system, user) -> str.
"""

from app.llm.client import LLMReply


class ScriptedLLM:
    provider = "scripted"
    model = "fake-1"
    available = True
    unavailable_reason = None

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls: list[dict] = []

    def complete(self, system: str, user: str, json_schema: dict | None = None) -> LLMReply:
        self.calls.append({"system": system, "user": user, "schema": json_schema})
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        text = answer(system, user) if callable(answer) else answer
        return LLMReply(text=text, tokens_in=100, tokens_out=20)
