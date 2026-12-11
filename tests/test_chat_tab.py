"""Chat tab wiring, run headless with Streamlit's AppTest (no index, no Groq)."""

import pytest
from streamlit.testing.v1 import AppTest

from src.rag.stock import RatioRow, StockContext
from src.ui import chat_tab
from src.ui.chat_support import WELCOME_TITLE, suggested_questions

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


def test_chat_run_blanks_the_welcome_slot_so_it_clears_at_once(app):
    # The welcome has its own slot. On the chat screen that slot holds an empty
    # element, which removes the welcome at once instead of leaving it faded
    # behind the chat until the first (slow) answer is done.
    app.setattr(chat_tab, "answer", lambda q: {"answer": "A fake answer.", "sources": []})

    at = _ask("What is a moat?")

    types = [c.type for c in at.main.children.values() if c.type != "html"]
    assert types[0] == "empty"
    assert len(types) == 2


def test_phrases_rotate_while_the_library_loads(app):
    checks = iter([True, True, True])
    app.setattr(chat_tab, "warmup_running", lambda: next(checks, False))
    app.setattr(chat_tab, "answer", lambda q: {"answer": "A fake answer.", "sources": []})
    shown = []
    real_pick = chat_tab.pick_phrase

    def spy(previous, rng=None):
        phrase = real_pick(previous, rng)
        shown.append(phrase)
        return phrase

    app.setattr(chat_tab, "pick_phrase", spy)

    at = _ask("What is a moat?")

    assert not at.exception
    # One phrase per loading tick, then one for the answer, never repeating.
    assert len(shown) >= 3
    assert all(a != b for a, b in zip(shown, shown[1:], strict=False))
    assert at.session_state["last_phrase"] == shown[-1]


def test_thinking_phrase_is_gone_once_the_answer_shows(app):
    from src.ui.chat_support import THINKING_PHRASES

    app.setattr(chat_tab, "answer", lambda q: {"answer": "A fake answer.", "sources": []})

    at = _ask("What is a moat?")

    texts = [m.value for m in at.markdown]
    assert "A fake answer." in texts
    assert not any(t in THINKING_PHRASES for t in texts)


# --- Issue #19: a stock attached from the dashboard -----------------------------------

NVDA = StockContext("NVDA", "NVIDIA Corp", (RatioRow("Gross Margin", "71.0%", ">= 40%", "Pass"),))


@pytest.fixture
def asked(app):
    """Records the stock each answer() call received (None for a plain question)."""
    calls = []

    def fake(question, stock=None):
        calls.append((question, stock))
        return {"answer": "A fake answer.", "sources": SOURCES}

    app.setattr(chat_tab, "answer", fake)
    return calls


def _attached() -> AppTest:
    """The chat page right after "Ask Buffett about NVDA" on the dashboard."""
    at = AppTest.from_function(_script)
    at.session_state["stock"] = NVDA
    return at.run()


def _keys(at) -> list[str]:
    return [b.key for b in at.button]


def test_attached_stock_skips_welcome_and_asks_nothing(asked):
    at = _attached()
    assert not at.exception
    assert asked == []
    assert [c.key for c in at.chat_input] == ["ask"]
    assert not any(WELCOME_TITLE in m.value for m in at.markdown)
    assert "drop-stock" in _keys(at)


def test_suggestions_fill_the_input_without_sending(asked):
    at = _attached()
    labels = [b.label for b in at.button if b.key and b.key.startswith("suggest-")]
    assert labels == suggested_questions("NVDA")
    at.button(key="suggest-1").click().run()
    # The box shows the text; nothing is submitted until the user sends it
    assert at.chat_input(key="ask").value == suggested_questions("NVDA")[1]
    assert asked == []


def test_sent_question_carries_the_stock(asked):
    at = _attached()
    at.chat_input(key="ask").set_value("Is NVDA's tax rate a problem?").run()
    assert asked == [("Is NVDA's tax rate a problem?", NVDA)]
    user, reply = at.session_state["messages"]
    assert user["stock"] == NVDA and reply["stock"] == NVDA
    assert not [k for k in _keys(at) if k.startswith("suggest-")]  # asked: suggestions go


def test_answer_shows_stock_data_apart_from_sources(asked):
    at = _attached()
    at.chat_input(key="ask").set_value("Is NVDA's tax rate a problem?").run()
    labels = [p.proto.popover.label for p in at.get("popover")]
    assert "NVDA ratio data" in labels
    assert any(c.value == "Stock data" for c in at.caption)
    assert any(c.value == "Sources" for c in at.caption)


def test_follow_up_keeps_the_stock(asked):
    at = _attached()
    at.chat_input(key="ask").set_value("Is NVDA's tax rate a problem?").run()
    at.chat_input(key="ask").set_value("And its margins?").run()
    assert asked[-1] == ("And its margins?", NVDA)


def test_removing_the_chip_drops_the_stock(asked):
    at = _attached()
    at.chat_input(key="ask").set_value("Is NVDA's tax rate a problem?").run()
    at.button(key="drop-stock").click().run()
    assert at.session_state["stock"] is None
    assert "drop-stock" not in _keys(at)
    at.chat_input(key="ask").set_value("What is a moat?").run()
    assert asked[-1] == ("What is a moat?", None)
    assert "stock" not in at.session_state["messages"][-1]


def test_plain_chat_has_no_chip(asked):
    at = _ask("What is a moat?")
    assert "drop-stock" not in _keys(at)
    assert asked == [("What is a moat?", None)]
