"""Placeholder tests: check the interfaces return the agreed shapes."""
from src.fundamentals.ratios import RatioResult, compute_ratios
from src.rag.chain import answer


def test_answer_shape():
    result = answer("What is Buffett's view on debt?")
    assert set(result) == {"answer", "sources"}


def test_compute_ratios_shape():
    statements = {"income": None, "balance": None, "cashflow": None}
    assert all(isinstance(r, RatioResult) for r in compute_ratios(statements))
