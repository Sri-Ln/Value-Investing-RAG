"""Fundamentals dashboard tab. Owner: UI. Owns the yfinance cache."""

import logging

import streamlit as st

from src.fundamentals.fetch import get_statements
from src.fundamentals.ratios import compute_ratios
from src.ui.dashboard_support import ratio_table, statement_table
from src.ui.scorecard import render_scorecard, render_trends

log = logging.getLogger(__name__)

ROW_HEIGHT = 35  # Streamlit's default dataframe row height, in px
RESULT_COLORS = {"Pass": "color: #1a7f37", "Fail": "color: #cf222e"}
STATEMENTS = [
    ("income", "Income statement"),
    ("balance", "Balance sheet"),
    ("cashflow", "Cash flow statement"),
]


@st.cache_data(ttl=3 * 3600, show_spinner=False)
def load_statements(ticker: str):
    return get_statements(ticker)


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
    ticker = st.text_input("Stock symbol", value="AAPL", max_chars=10).strip().upper()
    if not ticker:
        st.info("Enter a stock symbol, e.g. AAPL, MSFT or KO.")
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
