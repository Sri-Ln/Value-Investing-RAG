"""Fundamentals dashboard tab. Owner: UI. Owns the yfinance cache."""

import logging

import streamlit as st

from src.fundamentals.fetch import get_statements
from src.fundamentals.ratios import compute_ratios
from src.ui.chat_theme import chat_css
from src.ui.dashboard_support import ratio_table, statement_table
from src.ui.scorecard import render_scorecard, render_trends
from src.ui.ticker_search import load_companies, option_label, resolve, search_yahoo

log = logging.getLogger(__name__)

ROW_HEIGHT = 35  # Streamlit's default dataframe row height, in px
RESULT_COLORS = {"Pass": "color: #1a7f37", "Fail": "color: #cf222e"}
STATEMENTS = [
    ("income", "Income statement"),
    ("balance", "Balance sheet"),
    ("cashflow", "Cash flow statement"),
]
DEFAULT_TICKER = "AAPL"
SUGGESTED = ["BRK-B", "AAPL", "KO", "AXP", "BAC", "CVX"]  # companies Buffett owns


@st.cache_data(ttl=3 * 3600, show_spinner=False)
def load_statements(ticker: str):
    return get_statements(ticker)


@st.cache_data(show_spinner=False)
def companies():
    return load_companies()


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def search_companies(text: str):
    return search_yahoo(text)


def _names() -> dict[str, str]:
    """Symbol -> company name: the built-in list plus names found on Yahoo this session."""
    listed = companies()
    return {**dict(zip(listed["symbol"], listed["name"], strict=True)), **st.session_state.found}


def _label(symbol: str) -> str:
    name = _names().get(symbol)
    return option_label(symbol, name) if name else symbol


def _load(symbol: str, name: str | None = None) -> None:
    """Callback: show this ticker. Runs before the widgets, so it may set the picker."""
    if name:
        st.session_state.found[symbol] = name
    st.session_state.ticker = symbol
    st.session_state.picker = _label(symbol)
    st.session_state.choices = []


def _submit() -> None:
    """Callback for a pick, Enter, or Analyze: load the ticker or offer "Did you mean"."""
    text = st.session_state.picker
    if not text:
        st.session_state.ticker = None
        st.session_state.choices = []
        return
    found = resolve(text, companies(), search_companies)
    if found.ticker:
        _load(found.ticker)
    else:
        st.session_state.choices = found.choices
        st.session_state.query = text


def _ticker_input() -> str | None:
    """Searchable company/ticker picker, Analyze button and suggested tickers."""
    state = st.session_state
    if "ticker" not in state:
        state.found, state.choices = {}, []
        state.ticker = DEFAULT_TICKER
        state.picker = _label(DEFAULT_TICKER)
    st.html(chat_css())  # starter-button style shared with the chat tab

    options = [option_label(s, n) for s, n in _names().items()]
    if state.picker and state.picker not in options:
        options.append(state.picker)  # a typed ticker outside the list
    row = st.columns([6, 1], vertical_alignment="bottom")
    row[0].selectbox(
        "Company or ticker",
        options,
        key="picker",
        placeholder="Search a company or ticker, then pick a match or press Enter",
        accept_new_options=True,
        on_change=_submit,
    )
    row[1].button("Analyze", key="analyze", type="primary", width="stretch", on_click=_submit)

    if state.choices:
        st.caption(f'No exact match for "{state.query}". Did you mean:')
        with st.container(horizontal=True, key="starters-choices"):
            for symbol, name in state.choices:
                st.button(
                    option_label(symbol, name),
                    key=f"choice-{symbol}",
                    on_click=_load,
                    args=(symbol, name),
                )
    st.caption("Companies Buffett owns")
    with st.container(horizontal=True, key="starters-suggest"):
        for symbol in SUGGESTED:
            st.button(_label(symbol), key=f"suggest-{symbol}", on_click=_load, args=(symbol,))
    return None if state.choices else state.ticker


def _show_ratios(ticker: str, ratios) -> None:
    st.subheader(f"{ticker}: Warren Buffett's key financial ratios")
    render_scorecard(ratios)
    table = ratio_table(ratios)
    styled = table.style.map(lambda v: RESULT_COLORS.get(v, ""), subset=["Result"])
    st.dataframe(
        styled,
        width="stretch",
        height=(len(table) + 1) * ROW_HEIGHT + 3,  # all 14 rows, no inner scroll
        hide_index=True,
        column_order=["Ratio", "Value", "Result", "Rule", "Statement"],
        column_config={
            "Ratio": st.column_config.TextColumn(width="medium"),
            "Value": st.column_config.TextColumn(width="small"),
            "Result": st.column_config.TextColumn(width="small"),
        },
    )


def _show_statement(title: str, df) -> None:
    st.subheader(title)
    table = statement_table(df)
    if table.empty:
        st.info(f"No {title.lower()} reported for this ticker.")
        return
    config = {c: st.column_config.NumberColumn(format="compact") for c in table.columns}
    st.dataframe(table, width="stretch", column_config=config, placeholder="—")


def render():
    ticker = _ticker_input()
    if not ticker:
        if not st.session_state.choices:
            st.info("Search for a company or ticker, e.g. Apple or KO.")
        return
    try:
        with st.spinner(f"Loading financial statements for {ticker}…"):
            statements = load_statements(ticker)
    except ValueError:
        st.error(f"Couldn't find financial statements for **{ticker}**. Check the symbol.")
        return
    except Exception:
        log.exception("Loading statements for %s failed", ticker)
        st.error("Couldn't reach the market data service. Please try again in a minute.")
        return

    ratios = compute_ratios(statements)
    _show_ratios(ticker, ratios)
    render_trends(statements, ratios)
    for key, title in STATEMENTS:
        _show_statement(title, statements.get(key))
