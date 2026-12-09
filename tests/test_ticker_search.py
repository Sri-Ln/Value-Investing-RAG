"""Ticker search: built-in company list plus a Yahoo name lookup. No network."""

from types import SimpleNamespace

import pandas as pd
import pytest

from src.ui.ticker_search import (
    Resolution,
    load_companies,
    match_listed,
    normalize,
    option_label,
    resolve,
    search_yahoo,
)

COMPANIES = pd.DataFrame(
    {"symbol": ["AAPL", "BRK-B"], "name": ["Apple Inc.", "Berkshire Hathaway"]}
)


def boom(_text):
    raise ConnectionError("Yahoo is down")


def test_option_label():
    assert option_label("AAPL", "Apple Inc.") == "AAPL · Apple Inc."


@pytest.mark.parametrize("text,expected", [(" aapl ", "AAPL"), ("brk.b", "BRK-B")])
def test_normalize(text, expected):
    assert normalize(text) == expected


def test_match_listed_by_symbol_label_and_case():
    assert match_listed("aapl", COMPANIES) == "AAPL"
    assert match_listed("AAPL · Apple Inc.", COMPANIES) == "AAPL"
    assert match_listed("BRK.B", COMPANIES) == "BRK-B"
    assert match_listed("duolingo", COMPANIES) is None


def test_search_yahoo_keeps_us_equities_only():
    quotes = [
        {"symbol": "DUOL", "shortname": "Duolingo, Inc.", "quoteType": "EQUITY"},
        {"symbol": "DUOL34.SA", "shortname": "DUOLINGO INCDRN", "quoteType": "EQUITY"},
        {"symbol": "F.TO", "shortname": "FORD CDR", "quoteType": "ETF"},
        {"symbol": "DUOX", "shortname": "Some ETF", "quoteType": "ETF"},
    ]

    def fake(text, **kwargs):
        return SimpleNamespace(quotes=quotes)

    assert search_yahoo("duolingo", search=fake) == [("DUOL", "Duolingo, Inc.")]


def test_search_yahoo_limits_results_and_falls_back_to_longname():
    quotes = [{"symbol": f"S{i}", "longname": f"Name {i}", "quoteType": "EQUITY"} for i in range(6)]

    def fake(text, **kwargs):
        return SimpleNamespace(quotes=quotes)

    assert search_yahoo("x", search=fake) == [(f"S{i}", f"Name {i}") for i in range(4)]


def test_resolve_listed_skips_search():
    assert resolve("aapl", COMPANIES, boom) == Resolution("AAPL", [])


def test_resolve_exact_yahoo_symbol_loads():
    found = [("PLTR", "Palantir Technologies Inc.")]
    assert resolve("pltr", COMPANIES, lambda t: found) == Resolution("PLTR", [])


def test_resolve_name_offers_choices():
    found = [("F", "Ford Motor Company")]
    assert resolve("ford", COMPANIES, lambda t: found) == Resolution(None, found)


def test_resolve_no_results_tries_text_as_ticker():
    assert resolve("zzzzq", COMPANIES, lambda t: []) == Resolution("ZZZZQ", [])


def test_resolve_search_error_tries_text_as_ticker():
    assert resolve("pltr", COMPANIES, boom) == Resolution("PLTR", [])


def test_real_csv_loads():
    df = load_companies()
    assert len(df) > 450
    assert {"AAPL", "BRK-B", "KO"} <= set(df.symbol)
    assert list(df.columns) == ["symbol", "name"]
