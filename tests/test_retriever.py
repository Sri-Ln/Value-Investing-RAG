"""Issue #19: label-filtered ratio searches. The FAISS index is faked: no embeddings."""

import types

import pytest

from src.rag import retriever


def _doc(question: str) -> types.SimpleNamespace:
    meta = {"question": question, "answer": f"About {question}", "label": "Financial Ratios"}
    return types.SimpleNamespace(metadata=meta)


class FakeIndex:
    """Returns canned (doc, score) pairs per query; lower score = closer, as in FAISS."""

    def __init__(self, results: dict[str, list[tuple[str, float]]], ntotal: int = 650):
        self.results = results
        self.calls = []
        self.index = types.SimpleNamespace(ntotal=ntotal)

    def similarity_search_with_score(self, query, k=4, filter=None, fetch_k=20):
        self.calls.append({"query": query, "k": k, "filter": filter, "fetch_k": fetch_k})
        return [(_doc(q), s) for q, s in self.results.get(query, [])][:k]


@pytest.fixture
def fake(monkeypatch):
    def install(results, ntotal=650):
        index = FakeIndex(results, ntotal)
        monkeypatch.setattr(retriever, "get_index", lambda: index)
        return index

    return install


def test_searches_only_ratio_pairs_top_two_over_the_whole_index(fake):
    index = fake({"q1": [("Tax?", 0.3)]}, ntotal=650)
    retriever.retrieve_for_ratios(["q1"])
    assert index.calls == [
        {"query": "q1", "k": 2, "filter": {"label": "Financial Ratios"}, "fetch_k": 650}
    ]


def test_duplicates_keep_their_best_score(fake):
    fake(
        {
            "tax": [("Tax?", 0.3), ("Buybacks?", 0.9)],
            "treasury": [("Cash vs debt?", 0.5), ("Buybacks?", 0.4)],
        }
    )
    hits = retriever.retrieve_for_ratios(["tax", "treasury"])
    assert [h["question"] for h in hits] == ["Tax?", "Buybacks?", "Cash vs debt?"]
    assert hits[0] == {"question": "Tax?", "answer": "About Tax?", "label": "Financial Ratios"}


def test_result_is_capped(fake):
    results = {f"q{i}": [(f"A{i}", i / 10), (f"B{i}", i / 10 + 0.05)] for i in range(4)}
    fake(results)
    hits = retriever.retrieve_for_ratios(list(results), limit=5)
    assert [h["question"] for h in hits] == ["A0", "B0", "A1", "B1", "A2"]


def test_no_queries_no_search(fake):
    index = fake({})
    assert retriever.retrieve_for_ratios([]) == []
    assert index.calls == []
