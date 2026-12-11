"""Chat tab helpers: copy, labels, the source card, safe answering, index warm-up. Owner: UI.

No Streamlit here, so everything is unit-tested without a browser.
"""

import html
import logging
import random
import threading
from collections.abc import Callable

log = logging.getLogger(__name__)

_warmup_lock = threading.Lock()
_warmup_thread: threading.Thread | None = None

THINKING_PHRASES = (
    "Reading the shareholder letters…",
    "Looking for the moat…",
    "Checking the margin of safety…",
    "Weighing price against value…",
    "Thinking long term…",
    "Asking what Charlie would say…",
    "Reading the fine print…",
    "Waiting patiently, like a good investor…",
)
WARMUP_MESSAGE = "Getting the Q&A library ready (first question takes a few seconds longer)…"
ERROR_MESSAGE = "Something went wrong while answering. Please try again."
INTRO = (
    "Ask anything about how Warren Buffett invests. "
    "Answers come from our curated Q&A dataset, with sources."
)
WELCOME_TITLE = "What would you like to know about Buffett's investing?"
# Picked so each one retrieves an on-topic pair from a different label.
STARTER_QUESTIONS: tuple[str, ...] = (
    "How does Buffett define risk?",
    "What gross margin does Buffett look for?",
    "Can you time the market, according to Buffett?",
    "What did Buffett learn from his father?",
)


def suggested_questions(ticker: str) -> list[str]:
    """Shown above the input when a stock is attached; clicking one fills the input (#19)."""
    return [
        f"How does {ticker} measure up to Buffett's principles?",
        f"Which of Buffett's rules does {ticker} fail, and why do they matter?",
        f"Is {ticker}'s debt level acceptable by Buffett's standards?",
    ]


TOPICS = (
    "Personal Life",
    "Strategy Development",
    "Timing",
    "Risk Management",
    "Adaptability",
    "Psychology",
    "Financial Ratios",
)


def pick_phrase(previous: str | None, rng: random.Random | None = None) -> str:
    """A random thinking phrase, never the same as the previous one."""
    choices = [p for p in THINKING_PHRASES if p != previous]
    return (rng or random).choice(choices)


def short_label(question: str, limit: int = 42) -> str:
    """Shorten a question for a pill: cut at the last word boundary before `limit`, add "…"."""
    if len(question) <= limit:
        return question
    cut = question[:limit]
    space = cut.rfind(" ")
    if space > 0:
        cut = cut[:space]
    return cut.rstrip() + "…"


def topic_slug(label: str | None) -> str:
    """CSS-safe name for a topic: "Risk Management" -> "risk-management"; unknown -> "other"."""
    if label not in TOPICS:
        return "other"
    return label.lower().replace(" ", "-")


def source_card_html(source: dict) -> str:
    """Body of a source card. Dataset text is escaped: it is rendered as HTML."""
    parts = []
    label = source.get("label")
    if label:
        parts.append(f'<span class="src-tag topic-{topic_slug(label)}">{html.escape(label)}</span>')
    parts.append(f'<p class="src-q">{html.escape(source.get("question", ""))}</p>')
    if source.get("answer"):
        parts.append(f'<p class="src-a">{html.escape(source["answer"])}</p>')
    parts.append('<p class="src-foot">From our Buffett Q&amp;A dataset</p>')
    return '<div class="src-card">' + "".join(parts) + "</div>"


def safe_answer(question: str, answer_fn: Callable[[str], dict]) -> dict:
    """Call answer_fn; on any failure return a friendly message instead of raising.

    answer() already turns Groq errors into messages. This catches everything else
    (index build, data loading) so the user never sees a traceback.
    """
    try:
        return answer_fn(question)
    except Exception:  # deliberate catch-all: the tab must never show a traceback
        log.exception("answer() failed")
        return {"answer": ERROR_MESSAGE, "sources": []}


def start_warmup(build: Callable[[], object] | None = None) -> None:
    """Build the FAISS index in a background thread, once per server process.

    The page renders right away; the first question usually finds the index ready.
    Later calls are no-ops. The thread never calls Streamlit, and a failed build is
    only logged: the next question calls answer() and gets the normal error path.
    """
    global _warmup_thread
    with _warmup_lock:
        if _warmup_thread is not None:
            return
        if build is None:
            from src.rag.ingest import get_index

            build = get_index

        def run() -> None:
            try:
                build()
            except Exception:  # contained: a warm-up failure must not crash the app
                log.warning("Index warm-up failed", exc_info=True)

        _warmup_thread = threading.Thread(target=run, name="index-warmup", daemon=True)
        _warmup_thread.start()


def warmup_running() -> bool:
    """True while the warm-up thread is still building the index."""
    thread = _warmup_thread
    return thread is not None and thread.is_alive()


def wait_for_warmup(timeout: float | None = None) -> None:
    """Wait for the warm-up build to finish, so a question never starts a second build."""
    thread = _warmup_thread
    if thread is not None:
        thread.join(timeout)


def _reset_warmup_for_tests() -> None:
    global _warmup_thread
    with _warmup_lock:
        _warmup_thread = None
