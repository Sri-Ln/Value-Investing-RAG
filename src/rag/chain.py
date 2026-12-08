"""Prompt + Groq call. Owner: RAG chain.

No Streamlit here. The Groq key comes from the environment (.env is loaded on import)
and is never printed or logged.
"""

import os

from dotenv import load_dotenv

from src.rag.retriever import retrieve

load_dotenv()  # picks up GROQ_API_KEY from .env; doesn't override variables already set

LLM_MODEL = "openai/gpt-oss-20b"  # Prof's llama3-8b-8192 was shut down by Groq

SYSTEM_PROMPT = (
    "You answer questions about Warren Buffett's investing principles. "
    "Use only the context provided, which comes from a curated Q&A dataset. "
    "If the context doesn't cover the question, say so plainly instead of guessing, "
    "and don't use outside knowledge."
)

NO_KEY_MESSAGE = (
    "The chatbot isn't set up yet: GROQ_API_KEY is missing. "
    "Add it to .env (see .env.example) and restart the app."
)
BAD_KEY_MESSAGE = "Groq rejected the GROQ_API_KEY. Check the key in .env and restart the app."
LLM_ERROR_MESSAGE = "Couldn't get an answer from the language model right now. Please try again."


def build_prompt(question: str, hits: list[dict]) -> str:
    context = "\n\n".join(f"Q: {h['question']}\nA: {h['answer']}" for h in hits)
    return f"Context:\n{context}\n\nQuestion:\n{question}"


def _ask_llm(prompt: str, api_key: str) -> str:
    from groq import Groq

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content


def answer(question: str) -> dict:
    """Returns {"answer": str, "sources": list[dict]}; each source has question, answer, label."""
    # GroqError is the base of every Groq SDK error: auth, rate limit, timeout, network
    from groq import AuthenticationError, GroqError

    hits = retrieve(question)
    sources = [
        {"question": h["question"], "answer": h["answer"], "label": h["label"]} for h in hits
    ]

    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        return {"answer": NO_KEY_MESSAGE, "sources": sources}

    # Show fixed messages, never the error text: it can echo request details
    try:
        text = _ask_llm(build_prompt(question, hits), api_key)
    except AuthenticationError:
        return {"answer": BAD_KEY_MESSAGE, "sources": sources}
    except GroqError:
        return {"answer": LLM_ERROR_MESSAGE, "sources": sources}

    return {"answer": text or LLM_ERROR_MESSAGE, "sources": sources}
