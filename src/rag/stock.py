"""A stock's ratio results as plain data for the chatbot (#19). Owner: RAG chain.

The UI formats the values (it knows percent vs. dollars), so this module only holds
strings. No Streamlit here.
"""

from dataclasses import dataclass

OVERVIEW_QUERY = "What financial ratios does Buffett look at?"
# Many N/A ratios usually means the rules don't fit the business (banks, insurers)
FIT_QUERY = "Can Buffett's ratio rules be used for every company?"
MANY_NA = 3


@dataclass(frozen=True)
class RatioRow:
    name: str
    value: str  # already formatted, e.g. "71.0%" or "N/A"
    rule: str
    result: str  # "Pass" | "Fail" | "N/A"


@dataclass(frozen=True)
class StockContext:
    ticker: str
    name: str | None
    ratios: tuple[RatioRow, ...]


def stock_table(stock: StockContext) -> str:
    """Heading line, then one line per ratio, for the prompt."""
    company = f"{stock.name} ({stock.ticker})" if stock.name else stock.ticker
    lines = [f"Buffett's ratio checks for {company}, latest fiscal year:"]
    lines += [f"- {r.name}: {r.value} (rule: {r.rule}) -> {r.result}" for r in stock.ratios]
    return "\n".join(lines)


def ratio_queries(stock: StockContext) -> list[str]:
    """Searches in priority order: whether the rules fit (when many are N/A), then each failed
    ratio, then each N/A ratio. The overview question when everything passed."""
    failed = [r.name for r in stock.ratios if r.result == "Fail"]
    missing = [r.name for r in stock.ratios if r.result == "N/A"]
    queries = [FIT_QUERY] if len(missing) >= MANY_NA else []
    queries += [f"What does Buffett think about {name}?" for name in failed + missing]
    return queries or [OVERVIEW_QUERY]
