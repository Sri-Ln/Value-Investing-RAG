"""Buffett's 14 ratios. Owner: Fundamentals. No network calls inside.

Formulas follow Prof's notebook. Columns are compared by position (newest first),
never by hardcoded dates, so any ticker works.
"""
import math
from dataclasses import dataclass

import pandas as pd

from src.fundamentals.rules import RULES, evaluate


@dataclass
class RatioResult:
    name: str
    statement: str  # "income" | "balance" | "cashflow"
    value: float | None  # None when data is missing
    rule: str  # human-readable, e.g. ">= 40%"
    passed: bool | None  # None when it can't be evaluated


# Known yfinance row names per item; the first one found is used.
ALIASES = {
    "revenue": ["Total Revenue", "Operating Revenue"],
    "gross_profit": ["Gross Profit"],
    "sga": ["Selling General And Administration", "Selling General And Administrative"],
    "rnd": ["Research And Development"],
    "depreciation": ["Reconciled Depreciation", "Depreciation And Amortization"],
    "interest": ["Interest Expense", "Interest Expense Non Operating"],
    "operating_income": ["Operating Income", "Total Operating Income As Reported"],
    "tax": ["Tax Provision"],
    "pretax": ["Pretax Income"],
    "net_income": ["Net Income", "Net Income Common Stockholders"],
    "eps": ["Basic EPS", "Diluted EPS"],
    "cash": ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"],
    "current_debt": ["Current Debt", "Current Debt And Capital Lease Obligation"],
    "total_debt": ["Total Debt"],
    "total_assets": ["Total Assets"],
    "preferred": ["Preferred Stock", "Preferred Stock Equity"],
    "retained": ["Retained Earnings"],
    "treasury": ["Treasury Stock", "Treasury Shares Number"],
    "capex": ["Capital Expenditure"],
    "cf_net_income": ["Net Income From Continuing Operations", "Net Income"],
}


def _row(df: pd.DataFrame, item: str) -> pd.Series | None:
    """Look up a statement row through its aliases. None if the company doesn't report it."""
    if df is None or df.empty:
        return None
    for name in ALIASES[item]:
        if name in df.index:
            return df.loc[name].astype(float)
    return None


def _latest(s: pd.Series | None) -> float | None:
    if s is None or s.empty or pd.isna(s.iloc[0]):
        return None
    return float(s.iloc[0])


def _ratio(num: float | None, den: float | None) -> float | None:
    if num is None or den is None or den == 0:
        return None
    value = num / den
    return None if math.isnan(value) or math.isinf(value) else value


def _growth(s: pd.Series | None) -> float | None:
    """Newest year / previous year (Prof's EPS formula)."""
    if s is None or len(s) < 2:
        return None
    return _ratio(_latest(s), _latest(s.iloc[1:]))


def compute_ratios(statements: dict[str, pd.DataFrame]) -> list[RatioResult]:
    """Takes the output of get_statements(). No network calls inside."""
    inc = statements.get("income")
    bal = statements.get("balance")
    cf = statements.get("cashflow")

    def latest(df, item):
        return _latest(_row(df, item))

    gross = latest(inc, "gross_profit")
    total_debt = latest(bal, "total_debt")
    total_assets = latest(bal, "total_assets")
    capex = latest(cf, "capex")

    values = {
        "Gross Margin": _ratio(gross, latest(inc, "revenue")),
        "SG&A Expense Margin": _ratio(latest(inc, "sga"), gross),
        "R&D Expense Margin": _ratio(latest(inc, "rnd"), gross),
        "Depreciation Margin": _ratio(latest(inc, "depreciation"), gross),
        "Interest Expense Margin": _ratio(latest(inc, "interest"), latest(inc, "operating_income")),
        "Income Tax Expense": _ratio(latest(inc, "tax"), latest(inc, "pretax")),
        "Net Margin": _ratio(latest(inc, "net_income"), latest(inc, "revenue")),
        "EPS Growth": _growth(_row(inc, "eps")),
        "Cash > Debt": _ratio(latest(bal, "cash"), latest(bal, "current_debt")),
        "Adjusted Debt to Equity": (
            _ratio(total_debt, total_assets - total_debt)
            if total_debt is not None and total_assets is not None else None
        ),
        "Preferred Stock": latest(bal, "preferred"),
        "Retained Earnings Growth": _growth(_row(bal, "retained")),
        "Treasury Stock": latest(bal, "treasury"),
        "CapEx Margin": _ratio(-capex if capex is not None else None, latest(cf, "cf_net_income")),
    }

    return [
        RatioResult(name, RULES[name][0], values[name], RULES[name][1], evaluate(name, values[name]))
        for name in RULES
    ]


if __name__ == "__main__":
    import sys

    from src.fundamentals.fetch import get_statements

    for t in sys.argv[1:] or ["AAPL"]:
        print(f"\n== {t} ==")
        for r in compute_ratios(get_statements(t)):
            v = "N/A" if r.value is None else f"{r.value:.2f}"
            print(f"{r.name:<28} {v:>10}  {r.rule:<12} {r.passed}")
