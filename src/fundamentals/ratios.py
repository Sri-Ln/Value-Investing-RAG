"""Buffett's 14 ratios. Owner: Fundamentals. No network calls inside.

Formulas follow Prof's notebook. Columns are compared by position (newest first),
never by hardcoded dates, so any ticker works.
"""

import math
from dataclasses import dataclass

import pandas as pd

from src.fundamentals.fetch import get_row
from src.fundamentals.rules import RULES, evaluate


@dataclass
class RatioResult:
    name: str
    statement: str  # "income" | "balance" | "cashflow"
    value: float | None  # None when data is missing
    rule: str  # human-readable, e.g. ">= 40%"
    passed: bool | None  # None when it can't be evaluated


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
    """Newest / previous period, by position. None when the previous value isn't positive,
    because a ratio against a zero or negative base is meaningless."""
    if s is None or len(s) < 2:
        return None
    previous = _latest(s.iloc[1:])
    if previous is None or previous <= 0:
        return None
    return _ratio(_latest(s), previous)


EPS_ESTIMATE = "EPS (estimated)"


def estimate_eps(statements: dict[str, pd.DataFrame]) -> pd.DataFrame | None:
    """EPS from net income to common / year-end shares outstanding, for when yfinance returns
    no EPS rows (it currently returns none for any ticker, and no average share counts).

    Rows: the net income row, the shares row, then EPS_ESTIMATE. Columns: income statement
    periods, newest first. Year-end shares run a little below the year's average for
    companies that buy back stock, so the estimate is about 1-2% high; fine for growth.
    The two statements are matched by period label, not position: they can have different
    numbers of periods. None when either row is missing.
    """
    net_income = get_row(statements.get("income"), "common_net_income")
    shares = get_row(statements.get("balance"), "shares")
    if net_income is None or shares is None:
        return None
    shares = shares.reindex(net_income.index)
    shares = shares.where(shares > 0)
    eps = net_income / shares
    if eps.dropna().empty:
        return None
    return pd.DataFrame(
        [net_income, shares, eps], index=[net_income.name, shares.name, EPS_ESTIMATE]
    )


def eps_series(statements: dict[str, pd.DataFrame]) -> tuple[pd.Series | None, bool]:
    """EPS by period, newest first, and whether it's estimated: the reported Basic/Diluted EPS
    row when there is one, else estimate_eps(). (None, False) when neither is available."""
    reported = get_row(statements.get("income"), "eps")
    if reported is not None:
        return reported, False
    estimate = estimate_eps(statements)
    if estimate is None:
        return None, False
    return estimate.loc[EPS_ESTIMATE], True


def compute_ratios(statements: dict[str, pd.DataFrame]) -> list[RatioResult]:
    """Takes the output of get_statements(). No network calls inside."""
    inc = statements.get("income")
    bal = statements.get("balance")
    cf = statements.get("cashflow")

    def latest(df, item):
        return _latest(get_row(df, item))

    gross = latest(inc, "gross_profit")
    total_debt = latest(bal, "total_debt")
    total_assets = latest(bal, "total_assets")
    capex = latest(cf, "capex")
    eps, _ = eps_series(statements)

    values = {
        "Gross Margin": _ratio(gross, latest(inc, "revenue")),
        "SG&A Expense Margin": _ratio(latest(inc, "sga"), gross),
        "R&D Expense Margin": _ratio(latest(inc, "rnd"), gross),
        "Depreciation Margin": _ratio(latest(inc, "depreciation"), gross),
        "Interest Expense Margin": _ratio(latest(inc, "interest"), latest(inc, "operating_income")),
        "Income Tax Expense": _ratio(latest(inc, "tax"), latest(inc, "pretax")),
        "Net Margin": _ratio(latest(inc, "net_income"), latest(inc, "revenue")),
        "EPS Growth": _growth(eps),
        "Cash > Debt": _ratio(latest(bal, "cash"), latest(bal, "current_debt")),
        "Adjusted Debt to Equity": (
            _ratio(total_debt, total_assets - total_debt)
            if total_debt is not None and total_assets is not None
            else None
        ),
        # Not reported = no preferred stock, which passes the rule (needs a balance sheet)
        "Preferred Stock": (
            (latest(bal, "preferred") or 0.0) if bal is not None and not bal.empty else None
        ),
        "Retained Earnings Growth": _growth(get_row(bal, "retained")),
        "Treasury Stock": latest(bal, "treasury"),
        "CapEx Margin": _ratio(-capex if capex is not None else None, latest(cf, "cf_net_income")),
    }

    results = [
        RatioResult(
            name, RULES[name][0], values[name], RULES[name][2], evaluate(name, values[name])
        )
        for name in RULES
    ]
    # "Positive & Growing": a loss is never a pass, even when growth can't be computed
    # (a shrinking loss like -2 -> -1 has a non-positive base, so its value is N/A)
    eps_now = _latest(eps)
    for r in results:
        if r.name == "EPS Growth" and eps_now is not None and eps_now <= 0:
            r.passed = False
    return results


if __name__ == "__main__":
    import sys

    from src.fundamentals.fetch import get_statements

    for t in sys.argv[1:] or ["AAPL"]:
        print(f"\n== {t} ==")
        for r in compute_ratios(get_statements(t)):
            v = "N/A" if r.value is None else f"{r.value:.2f}"
            print(f"{r.name:<28} {v:>10}  {r.rule:<12} {r.passed}")
