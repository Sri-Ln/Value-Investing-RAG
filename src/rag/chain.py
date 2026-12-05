"""Prompt + Groq call. Owner: RAG chain."""
from src.rag.retriever import retrieve

LLM_MODEL = "openai/gpt-oss-20b"  # Prof's llama3-8b-8192 was shut down by Groq


def answer(question: str) -> dict:
    """Returns {"answer": str, "sources": list[dict]}; each source has question, label.

    TODO: build the prompt from the retrieved pairs and call Groq with LLM_MODEL.
    """
    hits = retrieve(question)
    return {
        "answer": f"(placeholder) You asked: {question}",
        "sources": [{"question": h["question"], "label": h["label"]} for h in hits],
    }
