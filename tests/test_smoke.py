"""Interface shape checks. No network or Groq key needed."""

import pandas as pd

from src.fundamentals.ratios import RatioResult, compute_ratios
from src.rag import chain


def test_answer_shape(monkeypatch):
    fake_hits = [{"question": "What is a moat?", "answer": "A lasting edge.", "label": "Timing"}]
    monkeypatch.setattr(chain, "retrieve", lambda question, k=2: fake_hits)
    # Covers the real chain (#8) too; the stub has no call_llm, hence raising=False
    monkeypatch.setattr(chain, "call_llm", lambda prompt: "A fake answer.", raising=False)

    result = chain.answer("What is Buffett's view on debt?")

    assert set(result) == {"answer", "sources"}
    assert isinstance(result["answer"], str)
    assert result["sources"] == [{"question": "What is a moat?", "label": "Timing"}]


def test_compute_ratios_shape():
    statements = {"income": pd.DataFrame(), "balance": pd.DataFrame(), "cashflow": pd.DataFrame()}
    results = compute_ratios(statements)
    assert results
    assert all(isinstance(r, RatioResult) for r in results)
    assert all(r.value is None and r.passed is None for r in results)  # no data -> all N/A
