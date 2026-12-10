"""Ratios match Prof's Apple numbers, and missing data never crashes."""

import numpy as np
import pandas as pd
import pytest

from src.fundamentals.ratios import EPS_ESTIMATE, compute_ratios, eps_series, estimate_eps

YEARS = pd.to_datetime(["2024-09-30", "2023-09-30"])  # newest first, as get_statements returns


def frame(rows):
    return pd.DataFrame(rows, index=YEARS).T


# Apple FY2024 / FY2023 figures from Prof's notebook output
APPLE = {
    "income": frame(
        {
            "Total Revenue": [391.035e9, 383.285e9],
            "Gross Profit": [180.683e9, 169.148e9],
            "Selling General And Administration": [26.097e9, 24.932e9],
            "Research And Development": [31.370e9, 29.915e9],
            "Reconciled Depreciation": [11.445e9, 11.519e9],
            "Interest Expense": [np.nan, 3.933e9],
            "Operating Income": [123.216e9, 114.301e9],
            "Tax Provision": [29.749e9, 16.741e9],
            "Pretax Income": [123.485e9, 113.736e9],
            "Net Income": [93.736e9, 96.995e9],
            "Basic EPS": [6.11, 6.16],
        }
    ),
    "balance": frame(
        {
            "Cash And Cash Equivalents": [29.943e9, 29.965e9],
            "Current Debt": [20.879e9, 15.807e9],
            "Total Debt": [106.629e9, 111.088e9],
            "Total Assets": [364.980e9, 352.583e9],
            "Retained Earnings": [-19.154e9, -0.214e9],
        }
    ),
    "cashflow": frame(
        {
            "Capital Expenditure": [-9.447e9, -10.959e9],
            "Net Income From Continuing Operations": [93.736e9, 96.995e9],
        }
    ),
}


def by_name(results):
    return {r.name: r for r in results}


def test_fourteen_ratios():
    assert len(compute_ratios(APPLE)) == 14


@pytest.mark.parametrize(
    "name, expected",
    [
        ("Gross Margin", 0.4621),
        ("SG&A Expense Margin", 0.1444),
        ("Depreciation Margin", 0.0633),
        ("Income Tax Expense", 0.2409),
        ("Net Margin", 0.2397),
        ("EPS Growth", 0.9919),
        ("Cash > Debt", 1.4341),
        ("Adjusted Debt to Equity", 0.4127),
        ("CapEx Margin", 0.1008),
    ],
)
def test_matches_prof_apple_numbers(name, expected):
    assert by_name(compute_ratios(APPLE))[name].value == pytest.approx(expected, abs=1e-3)


def test_missing_value_is_na_not_crash():
    r = by_name(compute_ratios(APPLE))["Interest Expense Margin"]  # Apple FY2024 is blank
    assert r.value is None and r.passed is None


def test_empty_statements_dont_crash():
    empty = {"income": pd.DataFrame(), "balance": pd.DataFrame(), "cashflow": pd.DataFrame()}
    assert all(r.value is None for r in compute_ratios(empty))


# ---- Issue #14 bugs found in the smoke test
def test_preferred_stock_not_reported_counts_as_none_and_passes():
    r = by_name(compute_ratios(APPLE))["Preferred Stock"]
    assert r.value == 0 and r.passed is True


def test_preferred_stock_reported_fails():
    data = {**APPLE, "balance": APPLE["balance"].copy()}
    data["balance"].loc["Preferred Stock"] = [20e9, 20e9]
    assert by_name(compute_ratios(data))["Preferred Stock"].passed is False


def test_retained_earnings_negative_base_is_na():
    r = by_name(compute_ratios(APPLE))["Retained Earnings Growth"]  # -19.2B vs -0.2B
    assert r.value is None and r.passed is None


def test_treasury_share_count_is_not_used_as_dollars():
    data = {**APPLE, "balance": APPLE["balance"].copy()}
    data["balance"].loc["Treasury Shares Number"] = [5e9, 5e9]
    r = by_name(compute_ratios(data))["Treasury Stock"]
    assert r.value is None and r.passed is None


# ---- Issue #13: "Positive & Growing"
def test_eps_growing_but_negative_fails():
    data = {**APPLE, "income": APPLE["income"].copy()}
    data["income"].loc["Basic EPS"] = [-1.0, -2.0]  # loss shrinking: previous base not positive
    r = by_name(compute_ratios(data))["EPS Growth"]
    assert r.passed is False


def test_eps_turning_negative_fails():
    data = {**APPLE, "income": APPLE["income"].copy()}
    data["income"].loc["Basic EPS"] = [-1.0, 2.0]  # profit to loss
    r = by_name(compute_ratios(data))["EPS Growth"]
    assert r.passed is False


def test_eps_missing_stays_na():
    data = {**APPLE, "income": APPLE["income"].drop(index="Basic EPS")}
    r = by_name(compute_ratios(data))["EPS Growth"]
    assert r.value is None and r.passed is None


# ---- EPS estimate: yfinance currently returns no EPS rows
def no_eps(net_income, shares, share_years=YEARS):
    income = APPLE["income"].drop(index="Basic EPS")
    income.loc["Net Income Common Stockholders"] = net_income
    balance = APPLE["balance"].copy()
    balance.loc["Ordinary Shares Number"] = pd.Series(shares, index=share_years)
    return {**APPLE, "income": income, "balance": balance}


def test_eps_estimated_from_net_income_and_shares():
    data = no_eps([100.0, 90.0], [10.0, 10.0])  # EPS 10.0 vs 9.0
    eps, estimated = eps_series(data)
    assert estimated and eps.tolist() == pytest.approx([10.0, 9.0])
    r = by_name(compute_ratios(data))["EPS Growth"]
    assert r.value == pytest.approx(10 / 9) and r.passed is True


def test_reported_eps_wins_over_estimate():
    data = no_eps([100.0, 90.0], [10.0, 10.0])
    data["income"].loc["Basic EPS"] = [6.11, 6.16]
    eps, estimated = eps_series(data)
    assert not estimated and eps.tolist() == [6.11, 6.16]


def test_eps_estimate_matches_periods_by_label():
    # The balance sheet has an extra, newer period: by position, 100 would pair with 5
    years = pd.to_datetime(["2025-09-30", "2024-09-30", "2023-09-30"])
    data = no_eps([100.0, 90.0], [5.0, 10.0, 9.0], share_years=years)
    estimate = estimate_eps(data)
    assert list(estimate.columns) == list(YEARS)
    assert estimate.loc[EPS_ESTIMATE].tolist() == pytest.approx([10.0, 10.0])


def test_eps_estimate_loss_still_fails():
    r = by_name(compute_ratios(no_eps([-50.0, 90.0], [10.0, 10.0])))["EPS Growth"]
    assert r.passed is False


def test_eps_estimate_needs_shares():
    data = no_eps([100.0, 90.0], [np.nan, 0.0])
    assert estimate_eps(data) is None
    assert by_name(compute_ratios(data))["EPS Growth"].passed is None


# ---- Issue #11: rule text matches the notebook wording
def test_rule_text_matches_notebook():
    rules = {r.name: r.rule for r in compute_ratios(APPLE)}
    assert rules["Gross Margin"] == "40% or higher"
    assert rules["EPS Growth"] == "Positive & Growing"
    assert rules["Treasury Stock"] == "Exists"
    assert rules["CapEx Margin"] == "< 25%"
