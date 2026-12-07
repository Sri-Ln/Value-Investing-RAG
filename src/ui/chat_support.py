"""Chat tab helpers: copy, labels, the source card and safe answering. Owner: UI.

No Streamlit here, so everything is unit-tested without a browser.
"""

import html
import logging
import random
from collections.abc import Callable

log = logging.getLogger(__name__)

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
STARTER_QUESTIONS: tuple[str, ...] = ()  # chosen by checking retrieval (see chat tab plan, Task 5)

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
