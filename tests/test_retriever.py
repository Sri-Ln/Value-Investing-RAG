"""Issue #19: label-filtered ratio searches. The FAISS index is faked: no embeddings."""

import types

import pytest

from src.rag import retriever


def _doc(question: str) -> types.SimpleNamespace:
    meta = {"question": question, "answer": f"About {question}", "label": "Financial Ratios"}
    return types.SimpleNamespace(metadata=meta)


class FakeIndex:
    """Returns canned docs per query, closest first, as FAISS does."""

    def __init__(self, results: dict[str, list[str]], ntotal: int = 650):
        self.results = results
        self.calls = []
        self.index = types.SimpleNamespace(ntotal=ntotal)

    def similarity_search(self, query, k=4, filter=None, fetch_k=20):
        self.calls.append({"query": query, "k": k, "filter": filter, "fetch_k": fetch_k})
        return [_doc(q) for q in self.results.get(query, [])][:k]


@pytest.fixture
def fake(monkeypatch):
    def install(results, ntotal=650):
        index = FakeIndex(results, ntotal)
        monkeypatch.setattr(retriever, "get_index", lambda: index)
        return index

    return install


def test_searches_only_ratio_pairs_top_two_over_the_whole_index(fake):
    index = fake({"q1": ["Tax?"]}, ntotal=650)
    retriever.retrieve_for_ratios(["q1"])
    assert index.calls == [
        {"query": "q1", "k": 2, "filter": {"label": "Financial Ratios"}, "fetch_k": 650}
    ]


def test_each_query_gets_its_best_pair_before_any_runner_up(fake):
    fake(
        {
            "tax": ["Tax?", "Buybacks?"],
            "treasury": ["Cash vs debt?", "Buybacks?"],
        }
    )
    hits = retriever.retrieve_for_ratios(["tax", "treasury"])
    assert [h["question"] for h in hits] == ["Tax?", "Cash vs debt?", "Buybacks?"]
    assert hits[0] == {"question": "Tax?", "answer": "About Tax?", "label": "Financial Ratios"}


def test_result_is_capped(fake):
    # Early queries (failed ratios come first) never lose their best pair to the cap
    results = {f"q{i}": [f"A{i}", f"B{i}"] for i in range(4)}
    fake(results)
    hits = retriever.retrieve_for_ratios(list(results), limit=5)
    assert [h["question"] for h in hits] == ["A0", "A1", "A2", "A3", "B0"]


def test_no_queries_no_search(fake):
    index = fake({})
    assert retriever.retrieve_for_ratios([]) == []
    assert index.calls == []
