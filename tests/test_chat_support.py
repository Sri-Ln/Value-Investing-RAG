"""Issue #17: chat tab helpers. No Streamlit, no network."""

import random

from src.ui.chat_support import (
    ERROR_MESSAGE,
    THINKING_PHRASES,
    pick_phrase,
    safe_answer,
    short_label,
    source_card_html,
    topic_slug,
)

LONG_QUESTION = "What is the 'risk of ruin' and why does Buffett care so much about it?"


def test_phrases_are_the_approved_eight():
    assert len(THINKING_PHRASES) == 8
    assert "Consulting the Omaha playbook…" not in THINKING_PHRASES
    assert "Staying inside the circle of competence…" not in THINKING_PHRASES


def test_pick_phrase_never_repeats_previous():
    rng = random.Random(0)
    previous = None
    for _ in range(50):
        phrase = pick_phrase(previous, rng)
        assert phrase in THINKING_PHRASES
        assert phrase != previous
        previous = phrase


def test_short_label_keeps_short_text():
    assert short_label("How does Warren Buffett define risk?") == (
        "How does Warren Buffett define risk?"
    )


def test_short_label_cuts_at_word_with_ellipsis():
    label = short_label(LONG_QUESTION)
    assert label.endswith("…")
    assert len(label) <= 43
    kept = label[:-1]
    assert LONG_QUESTION.startswith(kept)
    assert LONG_QUESTION[len(kept)] == " "  # cut lands on a word boundary


def test_topic_slug():
    assert topic_slug("Risk Management") == "risk-management"
    assert topic_slug("Financial Ratios") == "financial-ratios"
    assert topic_slug("Made Up") == "other"
    assert topic_slug(None) == "other"


def test_card_escapes_dataset_text():
    html = source_card_html(
        {"question": "Is <b>1 & 2</b> safe?", "answer": "Yes <script>x</script>", "label": "Timing"}
    )
    assert "&lt;b&gt;1 &amp; 2&lt;/b&gt;" in html
    assert "<b>1" not in html
    assert "<script>" not in html


def test_card_shows_tag_question_answer_and_footer():
    html = source_card_html(
        {"question": "How does Buffett define risk?", "answer": "Loss.", "label": "Risk Management"}
    )
    assert 'class="src-tag topic-risk-management"' in html
    assert "Risk Management" in html
    assert "How does Buffett define risk?" in html
    assert "Loss." in html
    assert "From our Buffett Q&amp;A dataset" in html


def test_card_without_answer_or_label():
    html = source_card_html({"question": "Q?"})
    assert "Q?" in html
    assert "From our Buffett Q&amp;A dataset" in html
    assert "src-tag" not in html


def test_safe_answer_passes_through():
    assert safe_answer("q", lambda q: {"answer": "a", "sources": []}) == {
        "answer": "a",
        "sources": [],
    }


def test_safe_answer_hides_exceptions():
    def broken(question):
        raise RuntimeError("boom secret")

    result = safe_answer("q", broken)
    assert result == {"answer": ERROR_MESSAGE, "sources": []}
    assert "boom" not in result["answer"]
