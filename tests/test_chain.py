"""Issue #8: prompt + Groq call. Retrieval and Groq are faked: no network, no key needed."""

import sys
import types
from typing import ClassVar

import pytest

from src.rag import chain

HITS = [
    {
        "question": "How does Buffett define risk?",
        "answer": "Risk comes from not knowing what you're doing.",
        "label": "Risk Management",
    },
    {
        "question": "What is an economic moat?",
        "answer": "A durable competitive advantage that protects profits.",
        "label": "Strategy Development",
    },
]


class FakeGroqError(Exception):
    """Stands in for groq.GroqError, the base of every Groq SDK error."""


class FakeAuthenticationError(FakeGroqError):
    """Stands in for groq.AuthenticationError (401: key rejected)."""


class FakeGroq:
    """Stands in for groq.Groq; records each chat.completions.create call."""

    calls: ClassVar[list] = []
    api_key = None
    reply = "Buffett says risk comes from not knowing what you're doing."
    error = None

    def __init__(self, api_key=None):
        FakeGroq.api_key = api_key
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        FakeGroq.calls.append(kwargs)
        if FakeGroq.error is not None:
            raise FakeGroq.error
        message = types.SimpleNamespace(content=FakeGroq.reply)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=message)])


@pytest.fixture
def groq(monkeypatch):
    FakeGroq.calls, FakeGroq.api_key, FakeGroq.error = [], None, None
    FakeGroq.reply = "Buffett says risk comes from not knowing what you're doing."
    fake_module = types.SimpleNamespace(
        Groq=FakeGroq,
        GroqError=FakeGroqError,
        AuthenticationError=FakeAuthenticationError,
    )
    monkeypatch.setitem(sys.modules, "groq", fake_module)
    monkeypatch.setattr(chain, "retrieve", lambda question, k=2: HITS)
    monkeypatch.setenv("GROQ_API_KEY", "test-key-123")
    return FakeGroq


def test_returns_llm_answer_and_sources(groq):
    result = chain.answer("How does Buffett think about risk?")
    assert result == {
        "answer": groq.reply,
        "sources": [
            {
                "question": "How does Buffett define risk?",
                "answer": "Risk comes from not knowing what you're doing.",
                "label": "Risk Management",
            },
            {
                "question": "What is an economic moat?",
                "answer": "A durable competitive advantage that protects profits.",
                "label": "Strategy Development",
            },
        ],
    }


def test_uses_llm_model_constant(groq):
    chain.answer("How does Buffett think about risk?")
    assert chain.LLM_MODEL == "openai/gpt-oss-20b"
    assert groq.calls[0]["model"] == chain.LLM_MODEL


def test_prompt_is_grounded_in_retrieved_pairs(groq):
    chain.answer("How does Buffett think about risk?")
    system, user = groq.calls[0]["messages"]
    assert system == {"role": "system", "content": chain.SYSTEM_PROMPT}
    assert "only" in chain.SYSTEM_PROMPT.lower()
    assert "doesn't cover" in chain.SYSTEM_PROMPT
    assert user["role"] == "user"
    for hit in HITS:
        assert f"Q: {hit['question']}\nA: {hit['answer']}" in user["content"]
    assert "How does Buffett think about risk?" in user["content"]


def test_key_is_read_from_environment(groq):
    chain.answer("How does Buffett think about risk?")
    assert groq.api_key == "test-key-123"


def test_missing_key_gives_clear_message(groq, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY")
    result = chain.answer("How does Buffett think about risk?")
    assert "GROQ_API_KEY" in result["answer"]
    assert groq.calls == []
    assert len(result["sources"]) == 2


def test_api_error_gives_clear_message_without_leaking_key(groq):
    groq.error = FakeGroqError("503 Service Unavailable (key test-key-123)")
    result = chain.answer("How does Buffett think about risk?")
    assert "language model" in result["answer"]
    assert "test-key-123" not in result["answer"]


def test_rejected_key_says_to_check_the_key(groq):
    groq.error = FakeAuthenticationError("401 Invalid API Key: test-key-123")
    result = chain.answer("How does Buffett think about risk?")
    assert "GROQ_API_KEY" in result["answer"] and "rejected" in result["answer"]
    assert "test-key-123" not in result["answer"]


def test_empty_reply_gives_clear_message(groq):
    groq.reply = None
    result = chain.answer("How does Buffett think about risk?")
    assert isinstance(result["answer"], str) and result["answer"]
    assert "language model" in result["answer"]
