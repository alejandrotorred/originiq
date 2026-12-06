"""The one door to language models (CLAUDE.md: all LLM calls go through here).

- client.py      the LLMClient interface, the default NoLLM, and get_llm_client()
- ollama.py      one adapter: a local Ollama server (off by default)
- structured.py  ask for JSON, validate it against a schema + extra checks, retry once

Nothing else in the app imports a provider directly, so switching providers (or
running with none) changes one setting, not the services.
"""
