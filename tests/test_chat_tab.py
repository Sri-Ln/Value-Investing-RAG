"""Chat tab wiring, run headless with Streamlit's AppTest (no index, no Groq)."""

import pytest
from streamlit.testing.v1 import AppTest

from src.ui import chat_tab
from src.ui.chat_support import WELCOME_TITLE

SOURCES = [{"question": "What is a moat?", "answer": "A lasting edge.", "label": "Timing"}]


def _script():
    from src.ui import chat_tab

    chat_tab.render()


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setattr(chat_tab, "start_warmup", lambda: None)
    monkeypatch.setattr(chat_tab, "warmup_running", lambda: False)
    monkeypatch.setattr(chat_tab, "wait_for_warmup", lambda timeout=None: True)
    return monkeypatch


def _ask(question: str) -> AppTest:
    at = AppTest.from_function(_script)
    at.run()
    at.chat_input[0].set_value(question).run()
    return at


def test_dollar_amounts_in_answer_are_not_rendered_as_math(app):
    app.setattr(chat_tab, "answer", lambda q: {"answer": "Pay $80 to $100.", "sources": []})

    at = _ask("Is $90 a fair price?")

    bodies = [m.value for m in at.markdown]
    assert "Pay \\$80 to \\$100." in bodies
    assert "Is \\$90 a fair price?" in bodies
    # History keeps the raw text; escaping is only for display.
    assert at.session_state["messages"][1]["content"] == "Pay $80 to $100."


def test_answer_is_saved_before_anything_else_renders(app):
    app.setattr(chat_tab, "answer", lambda q: {"answer": "A fake answer.", "sources": SOURCES})

    def interrupted(*args, **kwargs):
        raise RuntimeError("rerun stopped the script here")

    app.setattr(chat_tab, "_show_sources", interrupted)

    at = _ask("What is a moat?")

    messages = at.session_state["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[1] == {"role": "assistant", "content": "A fake answer.", "sources": SOURCES}


def test_empty_chat_shows_centered_welcome(app):
    at = AppTest.from_function(_script)
    at.run()

    assert not at.exception
    assert len(at.chat_input) == 1
    assert at.chat_input[0].key == "ask-welcome"
    assert any(WELCOME_TITLE in m.value for m in at.markdown)
    labels = [b.label for b in at.button]
    assert labels[:1] == ["How does Buffett define risk?"]


def test_question_from_welcome_input_is_answered_and_input_moves_down(app):
    app.setattr(chat_tab, "answer", lambda q: {"answer": "A fake answer.", "sources": []})

    at = AppTest.from_function(_script)
    at.run()
    at.chat_input(key="ask-welcome").set_value("What is a moat?").run()

    assert [m["role"] for m in at.session_state["messages"]] == ["user", "assistant"]
    assert [c.key for c in at.chat_input] == ["ask"]


def test_both_inputs_are_compact_and_lock_while_answering(app):
    import streamlit as st

    seen = []
    real = st.chat_input

    def spy(*args, **kwargs):
        seen.append(kwargs)
        return real(*args, **kwargs)

    app.setattr(st, "chat_input", spy)
    app.setattr(chat_tab, "answer", lambda q: {"answer": "A fake answer.", "sources": []})

    at = AppTest.from_function(_script)
    at.run()
    at.chat_input(key="ask-welcome").set_value("What is a moat?").run()

    assert {k["key"] for k in seen} == {"ask-welcome", "ask"}
    for kwargs in seen:
        assert kwargs["submit_mode"] == "disable"
        assert "height" not in kwargs  # default one-line box
