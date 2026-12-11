"""Similarity search. Owner: RAG data."""

from src.rag.ingest import get_index

TOP_K = 3  # eval with the ~4,400-pair dataset: top-2 77%, top-3 86%


def retrieve(question: str, k: int = TOP_K) -> list[dict]:
    """Return the k closest Q&A pairs as dicts with question, answer, label."""
    docs = get_index().similarity_search(question, k=k)
    return [dict(doc.metadata) for doc in docs]


RATIO_LABEL = "Financial Ratios"
RATIO_K = 2  # the right pair isn't always first for terse names like "Treasury Stock"
RATIO_LIMIT = 5


def retrieve_for_ratios(queries: list[str], limit: int = RATIO_LIMIT) -> list[dict]:
    """Search the Financial Ratios pairs once per query, keeping the queries' priority order.

    Pairs are taken in rounds: every query's closest pair first, in query order, then the
    runners-up. So the cap never drops an early query's best pair for a later query's.
    FAISS filters after fetching `fetch_k` neighbours, so fetch the whole index:
    otherwise the ratio pairs can fall outside the first 20 and never be seen.
    """
    if not queries:
        return []
    index = get_index()
    found = [
        index.similarity_search(
            q, k=RATIO_K, filter={"label": RATIO_LABEL}, fetch_k=index.index.ntotal
        )
        for q in queries
    ]
    picked: dict[str, dict] = {}
    for rank in range(RATIO_K):
        for docs in found:
            if rank < len(docs) and len(picked) < limit:
                pair = dict(docs[rank].metadata)
                picked.setdefault(pair["question"], pair)
    return list(picked.values())
