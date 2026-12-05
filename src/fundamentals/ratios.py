"""One function per Buffett ratio. Owner: Fundamentals. No network calls inside."""
from dataclasses import dataclass

import pandas as pd


@dataclass
class RatioResult:
    name: str
    statement: str  # "income" | "balance" | "cashflow"
    value: float | None  # None when data is missing
    rule: str  # human-readable, e.g. ">= 40%"
    passed: bool | None  # None when it can't be evaluated


def compute_ratios(statements: dict[str, pd.DataFrame]) -> list[RatioResult]:
    """Takes the output of get_statements(). TODO: replace placeholders with the 14 ratios."""
    return [
        RatioResult("Gross Margin", "income", None, ">= 40%", None),
        RatioResult("Adjusted Debt to Equity", "balance", None, "< 0.80", None),
        RatioResult("CapEx Margin", "cashflow", None, "< 25%", None),
    ]


if __name__ == "__main__":
    import sys

    from src.fundamentals.fetch import get_statements

    for t in sys.argv[1:] or ["AAPL"]:
        print(f"\n== {t} ==")
        for r in compute_ratios(get_statements(t)):
            v = "N/A" if r.value is None else f"{r.value:.2f}"
            print(f"{r.name:<28} {v:>10}  {r.rule:<12} {r.passed}")
