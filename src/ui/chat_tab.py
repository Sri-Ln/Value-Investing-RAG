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
INPUT_HEIGHT = 96  # px; room for a two-line question


def _input(key: str):
    # "disable" locks the input until the answer is drawn, so a second
    # question cannot interrupt the first.
    return st.chat_input(PLACEHOLDER, key=key, height=INPUT_HEIGHT, submit_mode="disable")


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


def render():
    st.set_page_config(layout="centered")
    start_warmup()
    st.html(chat_css())

    if "messages" not in st.session_state:
        st.session_state.messages = []
    messages = st.session_state.messages

    if not messages and "pending_question" not in st.session_state:
        _show_welcome()
        return

    for i, m in enumerate(messages):
        with st.chat_message(m["role"]):
            st.markdown(_md_safe(m["content"]))
            if m["role"] == "assistant":
                _show_sources(m.get("sources", []), i)

    # Outside tabs and containers, st.chat_input is pinned to the bottom.
    typed = _input("ask")
    question = typed or st.session_state.pop("pending_question", None)
    if not question:
        return

    messages.append({"role": "user", "content": question, "sources": []})
    with st.chat_message("user"):
        st.markdown(_md_safe(question))

    with st.chat_message("assistant"):
        if warmup_running():
            phrase = WARMUP_MESSAGE
        else:
            phrase = pick_phrase(st.session_state.get("last_phrase"))
            st.session_state.last_phrase = phrase
        with st.spinner(phrase):
            wait_for_warmup()
            result = safe_answer(question, answer)
            # Save before drawing anything: a rerun can stop the script at the
            # next st.* call, and the answer must not be lost from history.
            i = len(messages)
            messages.append(
                {"role": "assistant", "content": result["answer"], "sources": result["sources"]}
            )
        st.markdown(_md_safe(result["answer"]))
        _show_sources(result["sources"], i)
