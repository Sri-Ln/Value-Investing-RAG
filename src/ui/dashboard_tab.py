"""Fundamentals dashboard tab. Owner: UI. Owns the yfinance cache."""

import pandas as pd
import streamlit as st

from src.fundamentals.fetch import get_statements
from src.fundamentals.ratios import compute_ratios


@st.cache_data(ttl=3 * 3600)
def load_statements(ticker: str):
    return get_statements(ticker)


def render():
    ticker = st.text_input("Stock symbol", value="AAPL").strip().upper()
    if not ticker:
        return
    statements = load_statements(ticker)
    ratios = compute_ratios(statements)

    st.subheader(f"{ticker}: Warren Buffett's key financial ratios")
    st.dataframe(pd.DataFrame([r.__dict__ for r in ratios]), use_container_width=True)

    for key, title in [
        ("income", "Income statement"),
        ("balance", "Balance sheet"),
        ("cashflow", "Cash flow statement"),
    ]:
        st.subheader(title)
        st.dataframe(statements[key], use_container_width=True)
