"""Chatbot tab. Owner: UI."""

import streamlit as st

from src.rag.chain import answer
from src.ui.chat_support import (
    INTRO,
    STARTER_QUESTIONS,
    WARMUP_MESSAGE,
    WELCOME_TITLE,
    pick_phrase,
    safe_answer,
    short_label,
    source_card_html,
    start_warmup,
    topic_slug,
    wait_for_warmup,
    warmup_running,
)
from src.ui.chat_theme import chat_css


def _md_safe(text: str) -> str:
    # Streamlit renders Markdown; "$80 to $100" would otherwise render as LaTeX.
    return text.replace("$", "\\$")


def _show_sources(sources: list[dict], i: int) -> None:
    """One row of source pills under answer i; each opens a floating card."""
    if not sources:
        return
    with st.container(horizontal=True, key=f"sources-{i}", vertical_alignment="center"):
        st.caption("Sources", width="content")
        for j, source in enumerate(sources):
            slug = topic_slug(source.get("label", ""))
            with st.container(key=f"src-{slug}-{i}-{j}", width="content"):
                label = _md_safe(short_label(source.get("question", "")))
                with st.popover(label, icon=":material/format_quote:"):
                    st.html(source_card_html(source))


PLACEHOLDER = "Ask about Buffett's investing"


def _input(key: str):
    # "disable" locks the input until the answer is drawn, so a second
    # question cannot interrupt the first.
    return st.chat_input(PLACEHOLDER, key=key, submit_mode="disable")


def _show_welcome() -> None:
    """New chat: greeting, input and starter questions centered on the page."""
    st.space("large")
    st.space("large")
    with st.container(key="welcome"):
        st.markdown(f"## {WELCOME_TITLE}", text_alignment="center", anchors=False)
        st.caption(INTRO, text_alignment="center")
        typed = _input("ask-welcome")
        with st.container(horizontal=True, key="starters", horizontal_alignment="center"):
            for n, question in enumerate(STARTER_QUESTIONS):
                if st.button(question, key=f"starter-{n}"):
                    typed = question
    if typed:
        st.session_state.pending_question = typed
        st.rerun()


def _drop_stock() -> None:
    st.session_state.stock = None


def _stock_tag() -> None:
    """While a stock from the dashboard is attached, a pill that removes it."""
    stock = st.session_state.get("stock")
    if stock is None:
        return
    with st.container(horizontal=True, key="stock-tag", vertical_alignment="center"):
        st.button(
            f"About {stock.ticker}",
            key="drop-stock",
            icon=":material/close:",
            help=f"Answers use {stock.ticker}'s ratios. Click to stop.",
            on_click=_drop_stock,
        )


def _answer_fn():
    """answer() as safe_answer calls it: with the attached stock, if any."""
    stock = st.session_state.get("stock")
    if stock is None:
        return answer
    return lambda q: answer(q, stock=stock)


PHRASE_SECONDS = 2.5  # how long each thinking phrase shows while the library loads


def _answer_with_phrases(question: str, messages: list[dict]) -> dict:
    """Show rotating thinking phrases next to one spinner, then answer.

    The spinner is started once and only the phrase beside it changes, because
    st.spinner waits half a second before appearing and would blink if restarted.
    """
    status = st.empty()
    row = status.container(horizontal=True, vertical_alignment="center", gap="small")
    note = st.empty()
    phrase = st.session_state.get("last_phrase")
    with row.spinner(""):
        text = row.empty()
        while warmup_running():
            phrase = pick_phrase(phrase)
            text.markdown(phrase)
            note.caption(WARMUP_MESSAGE)
            wait_for_warmup(timeout=PHRASE_SECONDS)
        note.empty()
        phrase = pick_phrase(phrase)
        text.markdown(phrase)
        st.session_state.last_phrase = phrase
        result = safe_answer(question, _answer_fn())
        # Save before drawing anything: a rerun can stop the script at the
        # next st.* call, and the answer must not be lost from history.
        messages.append(
            {"role": "assistant", "content": result["answer"], "sources": result["sources"]}
        )
    status.empty()
    return result


def render():
    st.set_page_config(layout="centered")
    start_warmup()
    st.html(chat_css())

    if "messages" not in st.session_state:
        st.session_state.messages = []
    messages = st.session_state.messages

    # The welcome gets its own slot. On the chat screen that slot holds an empty
    # element, which removes the welcome at once; without it Streamlit leaves the
    # welcome faded behind the chat until the first (slow) answer is done.
    welcome_slot = st.empty()
    chat_area = st.container()
    tag_area = st.container()  # below the conversation, just above the pinned input

    if not messages and "pending_question" not in st.session_state:
        with welcome_slot.container():
            _show_welcome()
        return

    # Outside tabs and containers, st.chat_input is pinned to the bottom.
    typed = _input("ask")
    question = typed or st.session_state.pop("pending_question", None)
    with tag_area:
        _stock_tag()

    with chat_area:
        for i, m in enumerate(messages):
            with st.chat_message(m["role"]):
                st.markdown(_md_safe(m["content"]))
                if m["role"] == "assistant":
                    _show_sources(m.get("sources", []), i)

        if not question:
            return

        messages.append({"role": "user", "content": question, "sources": []})
        with st.chat_message("user"):
            st.markdown(_md_safe(question))

        with st.chat_message("assistant"):
            i = len(messages)
            result = _answer_with_phrases(question, messages)
            st.markdown(_md_safe(result["answer"]))
            _show_sources(result["sources"], i)
