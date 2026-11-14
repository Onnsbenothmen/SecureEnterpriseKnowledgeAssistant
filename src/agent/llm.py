"""LLM clients: mock (no model), Ollama and OpenAI-compatible HTTP endpoints.

The agent only needs a very small interface (``generate(messages)``).  Keeping
the clients dependency-free (``requests``) makes the project easy to run with
any local or hosted OpenAI-compatible endpoint by changing ``.env``.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Protocol

import requests

from src.config import Settings, get_settings

logger = logging.getLogger(__name__)

REFUSAL_ANSWER = (
    "Aucun document accessible ne contient cette information. "
    "Je ne peux pas répondre à partir des sources auxquelles vous avez accès."
)

_CITATION_BLOCK_RE = re.compile(
    r"\[(\d+)\]\s*(\[[^\]\n]+\])\s*\n(.*?)(?=\n\[\d+\]\s*\[|\Z)",
    re.DOTALL,
)
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
_WORD_RE = re.compile(r"[a-zà-ÿ0-9]+", re.IGNORECASE)
_STOPWORDS = {
    "le",
    "la",
    "les",
    "de",
    "des",
    "du",
    "un",
    "une",
    "et",
    "ou",
    "à",
    "au",
    "aux",
    "en",
    "dans",
    "sur",
    "pour",
    "par",
    "avec",
    "est",
    "sont",
    "que",
    "qui",
    "quel",
    "quelle",
    "quels",
    "quelles",
    "combien",
    "puis",
    "je",
    "mon",
    "ma",
    "mes",
    "the",
    "and",
    "for",
}


class LLMError(RuntimeError):
    """Raised when an LLM endpoint cannot produce an answer."""


class LLM(Protocol):
    """Minimal chat interface used by the agent and the judge."""

    name: str

    def generate(self, messages: list[dict[str, str]]) -> str:
        """Generate an answer from chat messages."""


def _tokens(text: str) -> set[str]:
    return {
        token.lower()
        for token in _WORD_RE.findall(text)
        if token.lower() not in _STOPWORDS and len(token) > 1
    }


class FakeLLM:
    """Deterministic extractive LLM used in mock mode and automated tests.

    It parses the context blocks prepared by the agent, selects the sentences
    that best overlap with the question and returns them with the exact
    citations from the context.  It never invents facts.
    """

    name = "fake"

    def generate(self, messages: list[dict[str, str]]) -> str:
        user_message = next(
            (message["content"] for message in reversed(messages) if message["role"] == "user"),
            "",
        )
        question = ""
        context = ""
        if "Question:" in user_message:
            remainder = user_message.split("Question:", 1)[1]
            if "Contexte autorisé:" in remainder:
                question, context = remainder.split("Contexte autorisé:", 1)
            else:
                question = remainder
        context = context.split("\n\nConsigne:", 1)[0]

        blocks = list(_CITATION_BLOCK_RE.finditer(context))
        if not blocks:
            return REFUSAL_ANSWER

        query_tokens = _tokens(question)
        candidates: list[tuple[float, str, str]] = []
        for block in blocks:
            citation = block.group(2).strip()
            text = " ".join(block.group(3).split())
            for sentence in _SENTENCE_RE.split(text):
                sentence = sentence.strip()
                if not sentence:
                    continue
                overlap = len(query_tokens & _tokens(sentence))
                candidates.append((overlap, sentence, citation))

        candidates.sort(key=lambda item: item[0], reverse=True)
        selected: list[tuple[str, str]] = []
        seen: set[str] = set()
        for overlap, sentence, citation in candidates:
            if overlap <= 0 and selected:
                continue
            if sentence in seen:
                continue
            seen.add(sentence)
            selected.append((sentence, citation))
            if len(selected) >= 4:
                break
        if not selected:
            return REFUSAL_ANSWER
        lines = [f"- {sentence} {citation}" for sentence, citation in selected]
        return "D'après les documents autorisés :\n\n" + "\n".join(lines)


class OllamaLLM:
    """Local Ollama chat model (``POST /api/chat``)."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.name = f"ollama:{settings.llm_model}"
        self.url = settings.ollama_base_url.rstrip("/") + "/api/chat"

    def generate(self, messages: list[dict[str, str]]) -> str:
        payload = {
            "model": self.settings.llm_model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.settings.llm_temperature,
                "num_predict": self.settings.llm_max_tokens,
            },
        }
        try:
            response = requests.post(
                self.url, json=payload, timeout=self.settings.llm_timeout_seconds
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise LLMError(f"Ollama request failed: {exc}") from exc
        data: dict[str, Any] = response.json()
        content = (data.get("message") or {}).get("content", "")
        if not content:
            raise LLMError("Ollama returned an empty response")
        return str(content).strip()


class OpenAICompatibleLLM:
    """Any OpenAI-compatible ``/chat/completions`` endpoint."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model = settings.openai_model or settings.llm_model
        self.name = f"openai:{self.model}"
        self.url = settings.openai_base_url.rstrip("/") + "/chat/completions"
        if not settings.openai_api_key:
            raise LLMError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")

    def generate(self, messages: list[dict[str, str]]) -> str:
        headers = {
            "Authorization": f"Bearer {self.settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.settings.llm_temperature,
            "max_tokens": self.settings.llm_max_tokens,
        }
        try:
            response = requests.post(
                self.url,
                json=payload,
                headers=headers,
                timeout=self.settings.llm_timeout_seconds,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise LLMError(f"OpenAI-compatible request failed: {exc}") from exc
        data: dict[str, Any] = response.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("Malformed OpenAI-compatible response") from exc
        return str(content).strip()


def create_llm(settings: Settings | None = None) -> LLM:
    """Create the answer-generation LLM from configuration."""
    settings = settings or get_settings()
    if settings.llm_provider == "mock":
        return FakeLLM()
    if settings.llm_provider == "ollama":
        return OllamaLLM(settings)
    if settings.llm_provider == "openai":
        return OpenAICompatibleLLM(settings)
    raise ValueError(f"Unknown LLM_PROVIDER: {settings.llm_provider!r}")


def create_judge(settings: Settings | None = None) -> LLM | None:
    """Create the LLM used for LLM-as-judge evaluation (``None`` = heuristics)."""
    settings = settings or get_settings()
    if settings.judge_provider == "mock":
        return None
    judge_settings = settings.model_copy(
        update={
            "llm_provider": settings.judge_provider,
            "llm_model": settings.judge_model or settings.llm_model,
            "openai_model": settings.judge_model or settings.openai_model,
        }
    )
    return create_llm(judge_settings)
