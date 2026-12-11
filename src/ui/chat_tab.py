"""Chatbot tab. Owner: UI."""

import html

import pandas as pd
import streamlit as st

from src.rag.chain import answer
from src.rag.stock import StockContext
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
    suggested_questions,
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


def _fill_input(question: str) -> None:
    st.session_state.ask = question  # fills the chat input; the user edits and sends it


def _show_attachment(slot, stock: StockContext, asked: bool) -> None:
    """Above the pinned input: suggested questions (until one is asked), then the stock
    shown like an attached file, with a button to remove it."""
    with slot:
        if not asked:
            with st.container(horizontal=True, key="suggest"):
                for n, question in enumerate(suggested_questions(stock.ticker)):
                    st.button(question, key=f"suggest-{n}", on_click=_fill_input, args=(question,))
        with st.container(horizontal=True, key="attach", vertical_alignment="center"):
            st.html('<div class="att-icon">▦</div>', width="content")
            st.html(
                f'<div class="att-name">{html.escape(stock.ticker)}</div>'
                f'<div class="att-sub">Ratio data · {len(stock.ratios)} rules</div>',
                width="content",
            )
            st.button(
                "",
                key="drop-stock",
                icon=":material/close:",
                type="tertiary",
                help=f"Remove {stock.ticker}'s ratio data from your questions",
                on_click=_drop_stock,
            )


def _show_stock_data(stock: StockContext | None, i: int) -> None:
    """The ratio table the model got with question i, apart from the Q&A sources."""
    if stock is None:
        return
    with st.container(horizontal=True, key=f"stockdata-{i}", vertical_alignment="center"):
        st.caption("Stock data", width="content")
        with st.container(key=f"datachip-{i}", width="content"):
            with st.popover(f"{stock.ticker} ratio data", icon=":material/table_chart:"):
                st.caption(
                    f"Sent to the model with the question: {stock.ticker}'s results on "
                    "Buffett's ratio rules"
                )
                rows = [[r.name, r.value, r.rule, r.result] for r in stock.ratios]
                table = pd.DataFrame(rows, columns=["Ratio", "Value", "Rule", "Result"])
                st.dataframe(table, hide_index=True)


def _show_question_tag(stock: StockContext | None, i: int) -> None:
    """Small "attached" tag on the corner of the user's question."""
    if stock is None:
        return
    with st.container(key=f"msgatt-{i}", width="content"):
        st.html(f'<span class="msg-att">▦ {html.escape(stock.ticker)} ratio data</span>')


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
        reply = {"role": "assistant", "content": result["answer"], "sources": result["sources"]}
        stock = st.session_state.get("stock")
        if stock is not None:
            reply["stock"] = stock
        messages.append(reply)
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
    stock = st.session_state.get("stock")

    # A stock attached on the dashboard skips the welcome: the chip and suggestions
    # sit above the pinned input instead.
    if not messages and "pending_question" not in st.session_state and stock is None:
        with welcome_slot.container():
            _show_welcome()
        return

    # Created before the input so it sits above it; filled once we know if a question came in
    attach_slot = st.bottom.container() if stock is not None else None
    # Outside tabs and containers, st.chat_input is pinned to the bottom.
    typed = _input("ask")
    question = typed or st.session_state.pop("pending_question", None)
    if stock is not None:
        asked = question is not None or any(m.get("stock") == stock for m in messages)
        _show_attachment(attach_slot, stock, asked)

    with chat_area:
        for i, m in enumerate(messages):
            with st.chat_message(m["role"]):
                st.markdown(_md_safe(m["content"]))
                if m["role"] == "user":
                    _show_question_tag(m.get("stock"), i)
                else:
                    _show_stock_data(m.get("stock"), i)
                    _show_sources(m.get("sources", []), i)

        if not question:
            return

        user = {"role": "user", "content": question, "sources": []}
        if stock is not None:
            user["stock"] = stock
        messages.append(user)
        with st.chat_message("user"):
            st.markdown(_md_safe(question))
            _show_question_tag(stock, len(messages) - 1)

        with st.chat_message("assistant"):
            i = len(messages)
            result = _answer_with_phrases(question, messages)
            st.markdown(_md_safe(result["answer"]))
            _show_stock_data(stock, i)
            _show_sources(result["sources"], i)
