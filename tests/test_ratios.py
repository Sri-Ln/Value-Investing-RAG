"""Ratios match Prof's Apple numbers, and missing data never crashes."""
import numpy as np
import pandas as pd
import pytest

from src.fundamentals.ratios import compute_ratios

YEARS = pd.to_datetime(["2024-09-30", "2023-09-30"])  # newest first, as get_statements returns


def frame(rows):
    return pd.DataFrame(rows, index=YEARS).T


# Apple FY2024 / FY2023 figures from Prof's notebook output
APPLE = {
    "income": frame({
        "Total Revenue": [391.035e9, 383.285e9], "Gross Profit": [180.683e9, 169.148e9],
        "Selling General And Administration": [26.097e9, 24.932e9],
        "Research And Development": [31.370e9, 29.915e9],
        "Reconciled Depreciation": [11.445e9, 11.519e9],
        "Interest Expense": [np.nan, 3.933e9], "Operating Income": [123.216e9, 114.301e9],
        "Tax Provision": [29.749e9, 16.741e9], "Pretax Income": [123.485e9, 113.736e9],
        "Net Income": [93.736e9, 96.995e9], "Basic EPS": [6.11, 6.16],
    }),
    "balance": frame({
        "Cash And Cash Equivalents": [29.943e9, 29.965e9], "Current Debt": [20.879e9, 15.807e9],
        "Total Debt": [106.629e9, 111.088e9], "Total Assets": [364.980e9, 352.583e9],
        "Retained Earnings": [-19.154e9, -0.214e9],
    }),
    "cashflow": frame({
        "Capital Expenditure": [-9.447e9, -10.959e9],
        "Net Income From Continuing Operations": [93.736e9, 96.995e9],
    }),
}


def by_name(results):
    return {r.name: r for r in results}


def test_fourteen_ratios():
    assert len(compute_ratios(APPLE)) == 14


@pytest.mark.parametrize("name, expected", [
    ("Gross Margin", 0.4621), ("SG&A Expense Margin", 0.1444), ("Depreciation Margin", 0.0633),
    ("Income Tax Expense", 0.2409), ("Net Margin", 0.2397), ("EPS Growth", 0.9919),
    ("Cash > Debt", 1.4341), ("Adjusted Debt to Equity", 0.4127), ("CapEx Margin", 0.1008),
])
def test_matches_prof_apple_numbers(name, expected):
    assert by_name(compute_ratios(APPLE))[name].value == pytest.approx(expected, abs=1e-3)


def test_missing_value_is_na_not_crash():
    r = by_name(compute_ratios(APPLE))["Interest Expense Margin"]  # Apple FY2024 is blank
    assert r.value is None and r.passed is None


def test_empty_statements_dont_crash():
    empty = {"income": pd.DataFrame(), "balance": pd.DataFrame(), "cashflow": pd.DataFrame()}
    assert all(r.value is None for r in compute_ratios(empty))
