"""Dashboard tab helpers: ratio table and statement formatting. Owner: UI.

No Streamlit here, so everything is unit-tested without a browser.
"""

import pandas as pd

from src.fundamentals.ratios import RatioResult
from src.fundamentals.rules import PERCENT_RATIOS
from src.rag.stock import RatioRow, StockContext

# Ratios that are a dollar amount, not a ratio
AMOUNT_RATIOS = {"Preferred Stock", "Treasury Stock"}
# Newest / previous ratios, shown as a multiple (1.12x = up 12%)
MULTIPLE_RATIOS = {"EPS Growth", "Retained Earnings Growth", "Cash > Debt"}

STATEMENT_TITLES = {"income": "Income", "balance": "Balance sheet", "cashflow": "Cash flow"}
RESULT_TEXT = {True: "Pass", False: "Fail", None: "N/A"}


def format_amount(value: float) -> str:
    """$1.23B style. Negative amounts keep their sign."""
    sign = "-" if value < 0 else ""
    value = abs(value)
    for unit, size in (("T", 1e12), ("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if value >= size:
            return f"{sign}${value / size:.2f}{unit}"
    return f"{sign}${value:,.0f}"


def format_value(name: str, value: float | None) -> str:
    if value is None:
        return "N/A"
    if name in PERCENT_RATIOS:
        return f"{value:.1%}"
    if name in AMOUNT_RATIOS:
        return format_amount(value)
    if name in MULTIPLE_RATIOS:
        return f"{value:.2f}x"
    return f"{value:.2f}"


def result_text(passed: bool | None) -> str:
    """Pass/Fail/N/A comes from `passed` only: EPS Growth can be N/A in value but still Fail."""
    return RESULT_TEXT[passed]


def stock_context(ticker: str, name: str | None, ratios: list[RatioResult]) -> StockContext:
    """The ratio results as the chatbot gets them (#19): values formatted as on the dashboard."""
    rows = tuple(
        RatioRow(r.name, format_value(r.name, r.value), r.rule, result_text(r.passed))
        for r in ratios
    )
    return StockContext(ticker, name, rows)


def ratio_table(ratios: list[RatioResult]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Ratio": r.name,
                "Statement": STATEMENT_TITLES.get(r.statement, r.statement),
                "Value": format_value(r.name, r.value),
                "Rule": r.rule,
                "Result": result_text(r.passed),
            }
            for r in ratios
        ]
    )


def score(ratios: list[RatioResult]) -> tuple[int, int]:
    """(passed, evaluated): N/A ratios don't count either way."""
    evaluated = [r for r in ratios if r.passed is not None]
    return sum(r.passed for r in evaluated), len(evaluated)


def statement_table(df: pd.DataFrame) -> pd.DataFrame:
    """Fiscal-period columns as plain dates; rows with no data in any period dropped."""
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.dropna(axis=0, how="all").copy()
    out.columns = [
        c.strftime("%Y-%m-%d") if hasattr(c, "strftime") else str(c) for c in out.columns
    ]
    out.index.name = None
    return out
