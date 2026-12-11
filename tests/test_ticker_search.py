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


def test_search_yahoo_prefers_the_full_name():
    # Yahoo cuts shortname off at about 31 characters (#42)
    quotes = [
        {
            "symbol": "TSM",
            "shortname": "Taiwan Semiconductor Manufactur",
            "longname": "Taiwan Semiconductor Manufacturing Company Limited",
            "quoteType": "EQUITY",
        }
    ]

    def fake(text, **kwargs):
        return SimpleNamespace(quotes=quotes)

    assert search_yahoo("TSM", search=fake) == [
        ("TSM", "Taiwan Semiconductor Manufacturing Company Limited")
    ]


def test_search_yahoo_limits_results_and_falls_back_to_shortname():
    quotes = [
        {"symbol": f"S{i}", "shortname": f"Name {i}", "quoteType": "EQUITY"} for i in range(6)
    ]

    def fake(text, **kwargs):
        return SimpleNamespace(quotes=quotes)

    assert search_yahoo("x", search=fake) == [(f"S{i}", f"Name {i}") for i in range(4)]


def test_search_yahoo_limits_results_and_uses_longname_alone():
    quotes = [{"symbol": f"S{i}", "longname": f"Name {i}", "quoteType": "EQUITY"} for i in range(6)]

    def fake(text, **kwargs):
        return SimpleNamespace(quotes=quotes)

    assert search_yahoo("x", search=fake) == [(f"S{i}", f"Name {i}") for i in range(4)]


def test_resolve_listed_skips_search():
    assert resolve("aapl", COMPANIES, boom) == Resolution("AAPL", [])


def test_resolve_exact_yahoo_symbol_loads_with_its_name():
    # The name Yahoo returned is kept, so the heading isn't just the ticker (#42)
    found = [("PLTR", "Palantir Technologies Inc.")]
    assert resolve("pltr", COMPANIES, lambda t: found) == Resolution(
        "PLTR", [], "Palantir Technologies Inc."
    )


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


NAMED = pd.DataFrame(
    {
        "symbol": ["KO", "BAC", "C", "F", "META"],
        "name": [
            "Coca-Cola Company",
            "Bank of America",
            "Citigroup",
            "Ford Motor Company",
            "Meta Platforms",
        ],
    }
)


def test_resolve_one_listed_name_loads_without_search():
    assert resolve("coca", NAMED, boom) == Resolution("KO", [])
    assert resolve("Ford", NAMED, boom) == Resolution("F", [])


def test_resolve_name_matches_word_starts_only():
    # "ola" is inside "Coca-Cola" but starts no word, so it's not a list match
    assert resolve("ola", NAMED, lambda t: []) == Resolution("OLA", [])


def test_resolve_several_listed_names_offer_choices_without_search():
    both = pd.concat([NAMED, pd.DataFrame({"symbol": ["BK"], "name": ["Bank of New York Mellon"]})])
    assert resolve("bank", both, boom) == Resolution(
        None, [("BAC", "Bank of America"), ("BK", "Bank of New York Mellon")]
    )


def test_resolve_name_ignores_spaces_and_punctuation():
    companies = pd.DataFrame(
        {"symbol": ["PANW", "KO"], "name": ["Palo Alto Networks", "Coca-Cola Company"]}
    )
    assert resolve("paloalto", companies, boom) == Resolution("PANW", [])
    assert resolve("alto networks", companies, boom) == Resolution("PANW", [])
    assert resolve("cocacola", companies, boom) == Resolution("KO", [])


SNAP_ON = pd.DataFrame({"symbol": ["SNA", "F"], "name": ["Snap-on", "Ford Motor Company"]})
SNAP = [("SNAP", "Snap Inc."), ("SNA", "Snap-on Incorporated")]


def test_exact_ticker_in_capitals_beats_a_list_name():
    # "SNAP" starts "Snap-on" (SNA), but typed in capitals it means the ticker
    assert resolve("SNAP", SNAP_ON, lambda t: SNAP) == Resolution("SNAP", [], "Snap Inc.")


def test_lowercase_word_matching_a_name_and_a_ticker_offers_both():
    result = resolve("snap", SNAP_ON, lambda t: SNAP)
    assert result.ticker is None
    assert ("SNA", "Snap-on") in result.choices and ("SNAP", "Snap Inc.") in result.choices
    ford = resolve("Ford", SNAP_ON, lambda t: [("FORD", "Forward Industries")])
    assert ford.choices == [("F", "Ford Motor Company"), ("FORD", "Forward Industries")]


def test_exact_symbol_anywhere_in_results_loads():
    found = [("NETS", "Netsol"), ("NET", "Cloudflare, Inc.")]
    assert resolve("NET", COMPANIES, lambda t: found) == Resolution("NET", [], "Cloudflare, Inc.")
