"""Find a ticker from what the user typed. Owner: UI.

A built-in list (S&P 500, data/tickers.csv) gives instant matches. Anything not in
it is looked up once on Yahoo by name. No Streamlit here; dashboard_tab.py caches.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yfinance as yf

COMPANIES_CSV = Path(__file__).resolve().parents[2] / "data" / "tickers.csv"
SEPARATOR = " · "
MAX_CHOICES = 4


@dataclass
class Resolution:
    """Either a ticker to load, or companies to offer as "Did you mean"."""

    ticker: str | None
    choices: list[tuple[str, str]] = field(default_factory=list)


def load_companies(path: Path = COMPANIES_CSV) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str)
    return df[["symbol", "name"]].sort_values("symbol").reset_index(drop=True)


def option_label(symbol: str, name: str) -> str:
    return f"{symbol}{SEPARATOR}{name}"


def normalize(text: str) -> str:
    """Yahoo-style symbol: upper case, BRK.B -> BRK-B."""
    return text.strip().upper().replace(".", "-")


def match_listed(text: str, companies: pd.DataFrame) -> str | None:
    """Symbol for a list option ("AAPL · Apple Inc.") or a listed symbol, any case."""
    symbol = normalize(text.split(SEPARATOR)[0])
    return symbol if symbol in set(companies["symbol"]) else None


def search_yahoo(text: str, search=yf.Search, limit: int = MAX_CHOICES) -> list[tuple[str, str]]:
    """US stocks matching a name or symbol: no ETFs, no foreign listings (".SA", ".TO")."""
    quotes = search(text, max_results=10, news_count=0).quotes
    found = []
    for q in quotes:
        symbol = q.get("symbol", "")
        if q.get("quoteType") != "EQUITY" or not symbol or "." in symbol:
            continue
        found.append((symbol, q.get("shortname") or q.get("longname") or symbol))
    return found[:limit]


def resolve(
    text: str,
    companies: pd.DataFrame,
    search_fn: Callable[[str], list[tuple[str, str]]],
) -> Resolution:
    """Listed -> load it. Else search by name: exact symbol loads, otherwise offer
    the matches. No matches or a search failure -> try the text as a ticker."""
    listed = match_listed(text, companies)
    if listed:
        return Resolution(listed)
    typed = normalize(text)
    try:
        found = search_fn(text.strip())
    except Exception:
        return Resolution(typed)
    if not found:
        return Resolution(typed)
    if found[0][0] == typed:
        return Resolution(typed)
    return Resolution(None, found)
