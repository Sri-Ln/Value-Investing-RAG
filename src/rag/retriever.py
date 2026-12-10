"""Similarity search. Owner: RAG data."""

from src.rag.ingest import get_index

TOP_K = 2


def retrieve(question: str, k: int = TOP_K) -> list[dict]:
    """Return the k closest Q&A pairs as dicts with question, answer, label."""
    docs = get_index().similarity_search(question, k=k)
    return [dict(doc.metadata) for doc in docs]


RATIO_LABEL = "Financial Ratios"
RATIO_K = 2  # the right pair isn't always first for terse names like "Treasury Stock"
RATIO_LIMIT = 5


def retrieve_for_ratios(queries: list[str], limit: int = RATIO_LIMIT) -> list[dict]:
    """Search the Financial Ratios pairs once per query; best-scoring unique pairs first.

    FAISS filters after fetching `fetch_k` neighbours, so fetch the whole index:
    otherwise the ratio pairs can fall outside the first 20 and never be seen.
    """
    if not queries:
        return []
    index = get_index()
    best: dict[str, tuple[float, dict]] = {}
    for query in queries:
        found = index.similarity_search_with_score(
            query, k=RATIO_K, filter={"label": RATIO_LABEL}, fetch_k=index.index.ntotal
        )
        for doc, score in found:
            pair = dict(doc.metadata)
            seen = best.get(pair["question"])
            if seen is None or score < seen[0]:
                best[pair["question"]] = (score, pair)
    ranked = sorted(best.values(), key=lambda item: item[0])
    return [pair for _, pair in ranked[:limit]]
