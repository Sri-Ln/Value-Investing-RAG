"""Prompt + Groq call. Owner: RAG chain.

No Streamlit here. The Groq key comes from the environment (.env is loaded on import)
and is never printed or logged.
"""

import os

from dotenv import load_dotenv

from src.rag.retriever import retrieve, retrieve_for_ratios
from src.rag.stock import StockContext, ratio_queries, stock_table

load_dotenv()  # picks up GROQ_API_KEY from .env; doesn't override variables already set

LLM_MODEL = "openai/gpt-oss-20b"  # Prof's llama3-8b-8192 was shut down by Groq

SYSTEM_PROMPT = (
    "You answer questions about Warren Buffett's investing principles. "
    "Use only the context provided, which comes from a curated Q&A dataset. "
    "If the context doesn't cover the question, say so plainly instead of guessing, "
    "and don't use outside knowledge."
)

# Used when the question is about a stock from the dashboard (#19)
STOCK_SYSTEM_PROMPT = (
    "You answer questions about a stock using Warren Buffett's investing principles. "
    "Use only the stock data and the context provided: the stock data is the company's "
    "results on Buffett's financial ratio rules, and the context comes from a curated Buffett "
    "Q&A dataset. Explain what the ratios say about the business the way Buffett would. "
    "N/A means the data is missing or the ratio doesn't apply to this kind of business; "
    "it is not a failure. "
    "Quote numbers only from the stock data and never invent numbers. If the stock data and "
    "context don't cover the question, say so plainly instead of guessing, and don't use "
    "outside knowledge. Don't tell the user to buy or sell."
)

NO_KEY_MESSAGE = (
    "The chatbot isn't set up yet: GROQ_API_KEY is missing. "
    "Add it to .env (see .env.example) and restart the app."
)
BAD_KEY_MESSAGE = "Groq rejected the GROQ_API_KEY. Check the key in .env and restart the app."
LLM_ERROR_MESSAGE = "Couldn't get an answer from the language model right now. Please try again."


def build_prompt(question: str, hits: list[dict], stock: StockContext | None = None) -> str:
    context = "\n\n".join(f"Q: {h['question']}\nA: {h['answer']}" for h in hits)
    prompt = f"Context:\n{context}\n\nQuestion:\n{question}"
    if stock is not None:
        prompt = f"Stock data:\n{stock_table(stock)}\n\n{prompt}"
    return prompt


def _merge(hits: list[dict], more: list[dict]) -> list[dict]:
    """hits, then the pairs from more that aren't already there (same question)."""
    seen = {h["question"] for h in hits}
    return hits + [h for h in more if h["question"] not in seen]


def _ask_llm(prompt: str, api_key: str, system: str = SYSTEM_PROMPT) -> str:
    from groq import Groq

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content


def answer(question: str, stock: StockContext | None = None) -> dict:
    """Returns {"answer": str, "sources": list[dict]}; each source has question, answer, label.

    With a stock (from the dashboard), its ratio results go into the prompt, and each ratio
    it didn't pass gets its own search over the Financial Ratios pairs.
    """
    # GroqError is the base of every Groq SDK error: auth, rate limit, timeout, network
    from groq import AuthenticationError, GroqError

    hits = retrieve(question)
    if stock is not None:
        hits = _merge(hits, retrieve_for_ratios(ratio_queries(stock)))
    sources = [
        {"question": h["question"], "answer": h["answer"], "label": h["label"]} for h in hits
    ]

    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        return {"answer": NO_KEY_MESSAGE, "sources": sources}

    # Show fixed messages, never the error text: it can echo request details
    try:
        system = SYSTEM_PROMPT if stock is None else STOCK_SYSTEM_PROMPT
        text = _ask_llm(build_prompt(question, hits, stock), api_key, system)
    except AuthenticationError:
        return {"answer": BAD_KEY_MESSAGE, "sources": sources}
    except GroqError:
        return {"answer": LLM_ERROR_MESSAGE, "sources": sources}

    return {"answer": text or LLM_ERROR_MESSAGE, "sources": sources}
