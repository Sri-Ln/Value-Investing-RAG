"""Fundamentals dashboard tab. Owner: UI. Owns the yfinance cache."""

import logging

import pandas as pd
import streamlit as st

from src.fundamentals.fetch import ALIASES, get_currency, get_statements
from src.fundamentals.history import ratio_history
from src.fundamentals.ratios import compute_ratios, estimate_eps
from src.fundamentals.rules import RULES
from src.ui.chat_support import start_warmup
from src.ui.chat_theme import chat_css
from src.ui.dashboard_support import format_value, ratio_table, result_text, stock_context
from src.ui.ratio_detail import (
    HIGHLIGHT,
    RATIO_INPUTS,
    STATEMENT_NAMES,
    pass_count,
    statement_view,
    trend_chart,
    used_rows,
    zero_every_year,
)
from src.ui.scorecard import render_scorecard
from src.ui.ticker_search import load_companies, option_label, resolve, search_yahoo

log = logging.getLogger(__name__)

ROW_HEIGHT = 35  # Streamlit's default dataframe row height, in px
RESULT_COLORS = {"Pass": "color: #1a7f37", "Fail": "color: #cf222e", "N/A": "color: #6b7180"}
BADGES = {"Pass": ":green-badge[Pass]", "Fail": ":red-badge[Fail]", "N/A": ":gray-badge[N/A]"}
SEARCH_WIDTH = 440  # px: tickers and names are short
STATEMENT_HEIGHT = 420  # px, about 10 rows; the rows a ratio uses are pinned on top
CARD_HEIGHT = 620  # px, the detail card's skeleton
# Heading row (company name | tiles). The skeleton and the page must use the same layout:
# Streamlit reuses the row, so a different alignment makes the name jump while loading.
HEAD_ROW = {"spec": [5, 6], "gap": "large", "vertical_alignment": "center"}
DEFAULT_TICKER = "AAPL"
SUGGESTED = ["BRK-B", "AAPL", "KO", "AXP", "BAC", "CVX"]  # companies Buffett owns
EPS_NOTE = (
    "Yahoo Finance doesn't report EPS for {ticker}, so it's estimated as net income ÷ "
    "year-end shares outstanding. That runs about 1–2% high for companies that buy back "
    "stock, which barely moves the year-over-year growth."
)
CURRENCY_NOTE = "Amounts are in {currency}, as the company reports them. Ratios aren't affected."
DISCLAIMER = (
    "Buffett's financial statement rules of thumb screen for business quality. They aren't a "
    "buy or sell signal on their own: Buffett also weighs whether he understands the business, "
    "how good its management is, and the price paid. Data comes from Yahoo Finance via "
    "yfinance and can be incomplete or delayed. For education only, not investment advice."
)


@st.cache_data(ttl=3 * 3600, show_spinner=False)
def load_statements(ticker: str):
    return get_statements(ticker)


@st.cache_data(ttl=3 * 3600, show_spinner=False)
def load_currency(ticker: str) -> str:
    """The statements' reporting currency; US dollars when yfinance doesn't say."""
    return get_currency(ticker) or "USD"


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
        _load(found.ticker, found.name)
    else:
        st.session_state.choices = found.choices
        st.session_state.query = text


def _ticker_input():
    """Searchable company/ticker picker, Analyze button and suggested tickers.

    Returns (ticker or None, slot right after Analyze for the "Chat about" button).
    The slot stays empty until the company has loaded.
    """
    state = st.session_state
    if "ticker" not in state:
        state.found, state.choices = {}, []
        state.ticker = DEFAULT_TICKER
        state.picker = _label(DEFAULT_TICKER)
    if "picker" not in state:  # dropped by Streamlit while the user was on the chat page
        state.picker = _label(state.ticker) if state.ticker else None
    st.html(chat_css())  # starter-button style shared with the chat tab

    options = [option_label(s, n) for s, n in _names().items()]
    if state.picker and state.picker not in options:
        options.append(state.picker)  # a typed ticker outside the list
    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        st.selectbox(
            "Company or ticker",
            options,
            key="picker",
            placeholder="Search a company or ticker, then pick a match or press Enter",
            accept_new_options=True,
            on_change=_submit,
            width=SEARCH_WIDTH,
        )
        st.button("Analyze", key="analyze", type="primary", on_click=_submit)
        chat_slot = st.empty()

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
    return (None if state.choices else state.ticker), chat_slot


def _ratio_table(ratios, currency: str) -> int:
    """All 14 ratios; click any cell to pick its row. Returns the picked row index."""
    table = ratio_table(ratios, currency)[["Ratio", "Value", "Rule", "Result"]]
    event = st.dataframe(
        table.style.map(lambda v: RESULT_COLORS.get(v, ""), subset=["Result"]),
        width="stretch",
        height=(len(table) + 1) * ROW_HEIGHT + 3,  # all 14 rows, no inner scroll
        hide_index=True,
        on_select="rerun",
        selection_mode="single-cell",
        key="ratio-pick",
    )
    st.caption("Click any ratio to see how it's calculated and where the numbers come from.")
    cells = event.selection.get("cells", []) if event and event.selection else []
    if cells:
        st.session_state.picked = cells[0][0]  # row of the clicked cell
    return min(st.session_state.get("picked", 0), len(ratios) - 1)


def _missing_note(ticker: str, name: str, missing: list[str]) -> str:
    rows = ", ".join(ALIASES[item][0] for item in missing)
    if name == "Preferred Stock":  # not reported = none, which passes
        return f"Not reported by {ticker}: {rows}, so it counts as none."
    return f"Not reported by {ticker}: {rows}, so this ratio shows N/A."


def _detail_card(ticker: str, r, statements, history, currency: str) -> list[str]:
    """Trend, rule and source rows for one ratio. Returns the row labels it used."""
    statement, items = RATIO_INPUTS[r.name]
    df = statements.get(statement)
    labels = used_rows(df, items)
    found = [label for label in labels if label]
    missing = [item for item, label in zip(items, labels, strict=True) if not label]
    series = history[r.name] if r.name in history else pd.Series(dtype=float)
    passed, years = pass_count(r.name, series)

    with st.container(border=True):
        top = st.columns([3, 1], vertical_alignment="center")
        top[0].markdown(f"#### {r.name}")
        top[1].markdown(BADGES[result_text(r.passed)], text_alignment="right")
        st.markdown(
            f"**{format_value(r.name, r.value, currency)}** · Buffett's rule: {r.rule}"
            + (f" · passed {passed} of {years} years" if years else "")
        )
        chart = trend_chart(r.name, series, currency)
        if chart is not None:
            st.altair_chart(chart, width="stretch")
        elif not missing:  # a missing row already gets a "Not reported" note below
            st.caption(
                "0 in every year, so there's no trend to draw."
                if zero_every_year(series)
                else "Not enough years of data to draw a trend."
            )

        st.markdown("**How it's calculated**")
        st.caption(RULES[r.name][1])
        estimate = estimate_eps(statements) if r.name == "EPS Growth" and not found else None
        if estimate is not None:
            _source_rows(statement_view(estimate.dropna(axis=1, how="all"), [], currency))
            st.caption(EPS_NOTE.format(ticker=ticker))
            st.caption("Source: Income statement (highlighted below) and balance sheet.")
            return [estimate.index[0]]  # the net income row, on the income statement
        if found:
            _source_rows(statement_view(df.loc[found], found, currency))
        if missing:
            st.caption(_missing_note(ticker, r.name, missing))
        where = STATEMENT_NAMES[statement]
        st.caption(f"Source: {where}, highlighted below." if found else f"Source: {where}.")
    return found


def _source_rows(table: pd.DataFrame) -> None:
    st.dataframe(
        table,
        width="stretch",
        hide_index=True,
        column_config={"Row": st.column_config.TextColumn(width="medium")},
    )


def _statements(r, used: list[str], statements, currency: str) -> None:
    """The statement the picked ratio reads, its rows highlighted and pinned on top."""
    st.subheader("Financial statements", anchor=False)
    statement = RATIO_INPUTS[r.name][0]
    if st.session_state.get("_last_ratio") != r.name:  # follow the picked ratio
        st.session_state["stmt-pick"] = STATEMENT_NAMES[statement]
        st.session_state["_last_ratio"] = r.name
    pick = st.segmented_control(
        "Statement", list(STATEMENT_NAMES.values()), key="stmt-pick", label_visibility="collapsed"
    )
    pick = pick or STATEMENT_NAMES[statement]  # clicking the selected one again clears it
    key = next(k for k, v in STATEMENT_NAMES.items() if v == pick)
    df = statements.get(key)
    if df is None or df.dropna(how="all").empty:
        st.info(f"No {pick.lower()} reported for this ticker.")
        return
    highlight = used if key == statement else []
    table = statement_view(df, highlight, currency)
    styled = table.style.apply(
        lambda row: [HIGHLIGHT if row["Row"] in highlight else ""] * len(row), axis=1
    )
    st.dataframe(
        styled,
        width="stretch",
        height=STATEMENT_HEIGHT,
        hide_index=True,
        column_config={"Row": st.column_config.TextColumn(width="large")},
    )
    if highlight:
        st.caption(f"Highlighted and moved to the top: the rows {r.name} uses.")


def _ratio_explorer(ticker: str, statements, currency: str) -> None:
    """Ratio table, detail card and statements. Not an st.fragment: a fragment inside the
    st.empty slot that swaps skeleton for page blanks the page in the browser."""
    ratios = compute_ratios(statements)
    left, right = st.columns([5, 6], gap="large")
    with left:
        r = ratios[_ratio_table(ratios, currency)]
    with right:
        used = _detail_card(ticker, r, statements, ratio_history(statements), currency)
    _statements(r, used, statements, currency)


def _skeleton() -> None:
    """Animated placeholders in the page's shape while a new company loads (no CSS)."""
    head = st.columns(**HEAD_ROW)
    head[0].skeleton(height=40)  # company heading
    head[1].skeleton(height=142)  # summary tiles + coverage note (measured in the browser)
    body = st.columns([5, 6], gap="large")
    body[0].skeleton(height=(len(RULES) + 1) * ROW_HEIGHT + 3)  # ratio table
    body[1].skeleton(height=CARD_HEIGHT)  # detail card


def _chat_button(slot, ticker: str) -> bool:
    """Tinted button beside Analyze (styled in chat_theme). True when clicked."""
    return slot.button(
        f"Chat about {ticker}",
        key="chat-about",
        icon=":material/forum:",
        help=(
            f"Opens the chatbot with {ticker}'s ratio results attached. "
            "Answers draw on Buffett's principles from our Q&A dataset."
        ),
    )


def _results(
    ticker: str, statements, chat_page=None, chat_slot=None, currency: str = "USD"
) -> None:
    ratios = compute_ratios(statements)
    name = _names().get(ticker)
    clicked = chat_slot is not None and _chat_button(chat_slot, ticker)
    if clicked:
        # Attached, not asked: the chat page shows it above the input with suggested questions
        st.session_state.stock = stock_context(ticker, name, ratios, currency)
        if chat_page is not None:
            st.switch_page(chat_page)
    head = st.columns(**HEAD_ROW)
    with head[0]:
        st.subheader(f"{name} ({ticker})" if name else ticker, anchor=False)
        if currency != "USD":
            st.caption(CURRENCY_NOTE.format(currency=currency))
    with head[1]:
        render_scorecard(ratios)
    _ratio_explorer(ticker, statements, currency)


def render(chat_page=None):
    """chat_page: the chatbot's st.Page, so the "Chat about" button can switch to it."""
    start_warmup()  # build the Q&A index now, so the chat doesn't wait for it
    _page(chat_page)
    st.divider()
    st.caption(DISCLAIMER)


def _page(chat_page=None):
    ticker, chat_slot = _ticker_input()
    if not ticker:
        if not st.session_state.choices:
            st.info("Search for a company or ticker, e.g. Apple or KO.")
        return
    slot = st.empty()  # skeleton first, then the page, in the same place
    if st.session_state.get("_shown") != ticker:
        with slot.container():
            _skeleton()  # Streamlit shows it only if loading takes over 0.5 s
    try:
        statements = load_statements(ticker)
    except ValueError:
        slot.empty()
        st.error(f"Couldn't find financial statements for **{ticker}**. Check the symbol.")
        return
    except Exception:
        log.exception("Loading statements for %s failed", ticker)
        slot.empty()
        st.error("Couldn't reach the market data service. Please try again in a minute.")
        return
    currency = load_currency(ticker)  # never raises; "USD" when unknown
    with slot.container():  # replaces the skeleton in place, so nothing below jumps
        _results(ticker, statements, chat_page, chat_slot, currency)
    st.session_state._shown = ticker
