"""#20: per-period ratio history and scorecard counts. No network."""

import pandas as pd
import pytest

from src.fundamentals.history import ratio_history
from src.fundamentals.ratios import RatioResult
from src.ui.scorecard import coverage_note, scorecard_counts

PERIODS = pd.to_datetime(["2024-09-30", "2023-09-30", "2022-09-30"])  # newest first


def statements():
    income = pd.DataFrame(
        {
            "Total Revenue": [400.0, 380.0, 360.0],
            "Gross Profit": [200.0, 171.0, 144.0],
            "Net Income": [100.0, 95.0, 72.0],
            "Basic EPS": [6.0, 5.0, 4.0],
        },
        index=PERIODS,
    ).T
    return {"income": income, "balance": pd.DataFrame(), "cashflow": pd.DataFrame()}


def test_one_row_per_period_oldest_first():
    history = ratio_history(statements())
    assert list(history.index) == ["2022-09-30", "2023-09-30", "2024-09-30"]


def test_values_per_period():
    history = ratio_history(statements())
    assert history["Gross Margin"].tolist() == pytest.approx([0.40, 0.45, 0.50])
    assert history["Net Margin"].tolist() == pytest.approx([0.20, 0.25, 0.25])


def test_growth_needs_a_previous_period():
    eps = ratio_history(statements())["EPS Growth"]
    assert pd.isna(eps.iloc[0])  # oldest period has nothing to compare with
    assert eps.iloc[1:].tolist() == pytest.approx([1.25, 1.2])


def test_latest_row_matches_compute_ratios():
    from src.fundamentals.ratios import compute_ratios

    latest = {r.name: r.value for r in compute_ratios(statements())}
    row = ratio_history(statements()).iloc[-1]
    assert row["Gross Margin"] == pytest.approx(latest["Gross Margin"])


def test_no_statements_gives_empty_history():
    empty = {"income": pd.DataFrame(), "balance": pd.DataFrame(), "cashflow": pd.DataFrame()}
    assert ratio_history(empty).empty


def test_scorecard_counts():
    ratios = [
        RatioResult("A", "income", 0.5, ">= 40%", True),
        RatioResult("B", "income", 0.1, ">= 40%", False),
        RatioResult("C", "income", None, ">= 40%", None),
        RatioResult("D", "income", None, "> 1", False),  # no value but still fails (EPS case)
    ]
    assert scorecard_counts(ratios) == {"Pass": 1, "Fail": 2, "N/A": 1}


def test_coverage_note():
    four = coverage_note({"Pass": 10, "Fail": 0, "N/A": 4}, 14)
    assert four.startswith("4 of 14 rules couldn't be checked")
    assert four.endswith("so they don't count toward the score.")
    one = coverage_note({"Pass": 13, "Fail": 0, "N/A": 1}, 14)
    assert one.startswith("1 of 14 rules couldn't be checked")
    assert one.endswith("so it doesn't count toward the score.")
    assert coverage_note({"Pass": 14, "Fail": 0, "N/A": 0}, 14) == "All 14 rules could be checked."
