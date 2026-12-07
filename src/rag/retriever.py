"""Similarity search. Owner: RAG data."""

from src.rag.ingest import get_index

TOP_K = 2


def retrieve(question: str, k: int = TOP_K) -> list[dict]:
    """Return the k closest Q&A pairs as dicts with question, answer, label."""
    docs = get_index().similarity_search(question, k=k)
    return [dict(doc.metadata) for doc in docs]
