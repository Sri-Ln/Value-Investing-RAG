"""Find a ticker from what the user typed. Owner: UI.

A built-in list (S&P 500, data/tickers.csv) gives instant matches. Anything not in
it is looked up once on Yahoo by name. No Streamlit here; dashboard_tab.py caches.
"""

import re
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
    name: str | None = None  # Yahoo's name for a ticker not in the built-in list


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


def _compact(text: str) -> str:
    """Lower case, letters and digits only: "Palo Alto" and "paloalto" compare equal."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _name_matches(query: str, name: str) -> bool:
    """True when the name, read from the start of any word, begins with the query."""
    return any(_compact(name[m.start() :]).startswith(query) for m in re.finditer(r"\b\w", name))


def match_names(text: str, companies: pd.DataFrame) -> list[tuple[str, str]]:
    """Listed companies whose name has a word starting with the text ("coca", "bank").
    Spaces and punctuation are ignored, so "paloalto" finds Palo Alto Networks."""
    query = _compact(text)
    if not query:
        return []
    hits = [
        (symbol, name)
        for symbol, name in zip(companies["symbol"], companies["name"], strict=True)
        if _name_matches(query, name)
    ]
    return hits[:MAX_CHOICES]


def search_yahoo(text: str, search=yf.Search, limit: int = MAX_CHOICES) -> list[tuple[str, str]]:
    """US stocks matching a name or symbol: no ETFs, no foreign listings (".SA", ".TO")."""
    quotes = search(text, max_results=10, news_count=0).quotes
    found = []
    for q in quotes:
        symbol = q.get("symbol", "")
        if q.get("quoteType") != "EQUITY" or not symbol or "." in symbol:
            continue
        # longname first: Yahoo cuts shortname off ("Taiwan Semiconductor Manufactur")
        found.append((symbol, q.get("longname") or q.get("shortname") or symbol))
    return found[:limit]


def resolve(
    text: str,
    companies: pd.DataFrame,
    search_fn: Callable[[str], list[tuple[str, str]]],
) -> Resolution:
    """Listed symbol -> load it. Otherwise ask Yahoo too:
    - an exact Yahoo symbol loads, unless the text also starts a listed name and wasn't
      typed in capitals ("Ford" is Ford Motor, not FORD), then both are offered;
    - one listed name loads, several are offered; else Yahoo's matches are offered.
    No matches or a search failure -> try the text as a ticker."""
    listed = match_listed(text, companies)
    if listed:
        return Resolution(listed)
    named = match_names(text, companies)
    typed = normalize(text)
    try:
        found = search_fn(text.strip())
    except Exception:
        found = []
    exact = next(((sym, name) for sym, name in found if sym == typed), None)
    if exact and (not named or text.strip() == text.strip().upper()):
        return Resolution(typed, name=exact[1])
    if exact:
        return Resolution(None, [*named[: MAX_CHOICES - 1], exact])
    if len(named) == 1:
        return Resolution(named[0][0])
    if named:
        return Resolution(None, named)
    if not found:
        return Resolution(typed)
    return Resolution(None, found)
