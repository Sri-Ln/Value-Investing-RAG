"""Issue #12: get_statements() and the row-lookup helper, with yfinance faked (no network)."""

import sys
import types

import numpy as np
import pandas as pd
import pytest

from src.fundamentals.fetch import get_currency, get_row, get_statements


def fake_yfinance(monkeypatch, financials, balancesheet=None, cashflow=None):
    ticker = types.SimpleNamespace(
        financials=financials,
        balancesheet=balancesheet if balancesheet is not None else pd.DataFrame(),
        cashflow=cashflow if cashflow is not None else pd.DataFrame(),
    )
    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(Ticker=lambda s: ticker))


def test_columns_newest_first_and_empty_periods_dropped(monkeypatch):
    cols = pd.to_datetime(["2022-06-30", "2024-06-30", "2023-06-30", "2021-06-30"])
    df = pd.DataFrame([[1.0, 3.0, 2.0, np.nan]], index=["Total Revenue"], columns=cols)
    fake_yfinance(monkeypatch, df)
    income = get_statements("msft")["income"]
    assert list(income.columns.year) == [2024, 2023, 2022]


def test_invalid_ticker_raises_clear_error(monkeypatch):
    fake_yfinance(monkeypatch, pd.DataFrame())
    with pytest.raises(ValueError, match="No financial statements found for 'APPL'"):
        get_statements("appl")


def test_empty_ticker_raises():
    with pytest.raises(ValueError, match="Ticker is empty"):
        get_statements("  ")


def test_row_helper_tries_aliases():
    df = pd.DataFrame([[5.0]], index=["Operating Revenue"], columns=["2024"])
    assert get_row(df, "revenue").iloc[0] == 5.0
    assert get_row(df, "gross_profit") is None
    assert get_row(pd.DataFrame(), "revenue") is None


def fake_info(monkeypatch, info=None, error=None):
    def ticker(symbol):
        if error:
            raise error
        return types.SimpleNamespace(info=info or {})

    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(Ticker=ticker))


def test_currency_comes_from_financial_currency(monkeypatch):
    fake_info(monkeypatch, {"financialCurrency": "TWD", "currency": "USD"})
    assert get_currency("tsm") == "TWD"


def test_currency_is_none_when_unknown_or_the_lookup_fails(monkeypatch):
    fake_info(monkeypatch, {"currency": "USD"})
    assert get_currency("AAPL") is None
    fake_info(monkeypatch, error=RuntimeError("Yahoo is down"))
    assert get_currency("AAPL") is None
    assert get_currency("  ") is None
