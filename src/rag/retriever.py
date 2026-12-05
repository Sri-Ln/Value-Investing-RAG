"""Similarity search. Owner: RAG data."""


def retrieve(question: str, k: int = 2) -> list[dict]:
    """Return the k closest Q&A pairs as dicts with question, answer, label.

    TODO: replace the placeholder with get_index().similarity_search(question, k=k).
    """
    return [{"question": "Placeholder question?", "answer": "Placeholder answer.", "label": "Timing"}]
