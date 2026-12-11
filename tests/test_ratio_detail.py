"""Ratio detail helpers: which statement rows a ratio reads, thresholds, chart. No network."""

import pandas as pd
import pytest

from src.fundamentals.fetch import ALIASES
from src.fundamentals.rules import RULES, evaluate
from src.ui.ratio_detail import (
    RATIO_INPUTS,
    THRESHOLDS,
    cell,
    fy_label,
    pass_count,
    statement_view,
    trend_chart,
    used_rows,
)


def test_every_ratio_has_inputs_from_known_aliases():
    assert set(RATIO_INPUTS) == set(RULES)
    for name, (statement, items) in RATIO_INPUTS.items():
        assert statement == RULES[name][0], name
        assert items and all(i in ALIASES for i in items), name


@pytest.mark.parametrize("name", THRESHOLDS)
def test_threshold_matches_rule(name):
    low, high = THRESHOLDS[name]
    eps = 1e-6
    if high is not None:  # a band: pass only inside it
        assert evaluate(name, low + eps) and evaluate(name, high - eps)
        assert not evaluate(name, low - eps) and not evaluate(name, high + eps)
    else:  # pass on one side of the line
        assert evaluate(name, low + eps) != evaluate(name, low - eps)


def test_used_rows_follows_alias_fallback():
    df = pd.DataFrame({"2024": [1.0, 2.0]}, index=["Gross Profit", "Operating Revenue"])
    assert used_rows(df, ["gross_profit", "revenue"]) == ["Gross Profit", "Operating Revenue"]
    assert used_rows(df, ["rnd"]) == [None]
    assert used_rows(pd.DataFrame(), ["revenue"]) == [None]
    assert used_rows(None, ["revenue"]) == [None]


def test_fy_label():
    assert fy_label("2026-09-30") == "FY26"
    assert fy_label(pd.Timestamp("2025-06-30")) == "FY25"


def test_pass_count_skips_missing_years():
    s = pd.Series([0.45, float("nan"), 0.38], index=["2024-09-30", "2025-09-30", "2026-09-30"])
    assert pass_count("Gross Margin", s) == (1, 2)


def test_cell_formats_by_row_kind():
    assert cell("Total Revenue", float("nan")) == "—"
    assert cell("Basic EPS", 6.111) == "$6.11"
    assert cell("Ordinary Shares Number", 1.5e10) == "15.00B shares"
    assert cell("Total Revenue", 4.1e11) == "$410.00B"


def test_cell_uses_the_reporting_currency():
    assert cell("Total Revenue", 3.809e12, "TWD") == "TWD 3.81T"
    assert cell("Basic EPS", 32.4, "TWD") == "TWD 32.40"
    assert cell("Ordinary Shares Number", 2.59e10, "TWD") == "25.90B shares"  # no currency


def test_statement_view_pins_used_rows_first():
    cols = [pd.Timestamp("2025-09-30"), pd.Timestamp("2024-09-30")]
    df = pd.DataFrame(
        [[1.0, 2.0], [3.0, 4.0], [None, None]],
        index=["Total Revenue", "Gross Profit", "Empty"],
        columns=cols,
    )
    out = statement_view(df, ["Gross Profit"])
    assert list(out["Row"]) == ["Gross Profit", "Total Revenue"]
    assert list(out.columns) == ["Row", "FY25", "FY24"]
    assert out.iloc[0]["FY25"] == "$3"


def _series(values):
    return pd.Series(values, index=[f"{y}-09-30" for y in range(2022, 2022 + len(values))])


def _marks(spec):
    return [layer["mark"]["type"] for layer in spec["layer"]]


def test_chart_has_flat_labels_and_threshold_line():
    spec = trend_chart("Gross Margin", _series([0.41, 0.43, 0.45])).to_dict()
    assert "rule" in _marks(spec)
    line = next(layer for layer in spec["layer"] if layer["mark"]["type"] == "line")
    assert line["encoding"]["x"]["axis"]["labelAngle"] == 0


def test_chart_without_threshold_for_amounts():
    spec = trend_chart("Treasury Stock", _series([1e9, 2e9])).to_dict()
    assert "rule" not in _marks(spec)


def test_no_chart_for_one_year():
    assert trend_chart("Gross Margin", _series([0.4, float("nan")])) is None


def test_no_chart_when_an_amount_is_zero_every_year():
    # A flat line at 0 has nothing to show, and its axis labels came out as "$NaN" (#52)
    assert trend_chart("Preferred Stock", _series([0.0, 0.0, 0.0])) is None
    assert trend_chart("Treasury Stock", _series([0.0, 0.0]), "TWD") is None
    assert trend_chart("Treasury Stock", _series([0.0, 2e9])) is not None
    # With a threshold line the axis has a range, so 0 every year still plots against the rule
    assert trend_chart("R&D Expense Margin", _series([0.0, 0.0, 0.0])) is not None


def _line(spec):
    return next(layer for layer in spec["layer"] if layer["mark"]["type"] == "line")


def test_chart_fixes_year_order_oldest_first():
    # Streamlit reuses a chart between companies; without an explicit order, years the
    # previous company didn't have are appended at the end.
    spec = trend_chart("Gross Margin", _series([0.41, 0.43, 0.45])).to_dict()
    assert _line(spec)["encoding"]["x"]["sort"] == ["FY22", "FY23", "FY24"]


@pytest.mark.parametrize(
    ("name", "fmt"),
    [("Gross Margin", ".0%"), ("Adjusted Debt to Equity", ".2~f"), ("Treasury Stock", "$~s")],
)
def test_chart_axis_in_the_ratios_unit(name, fmt):
    spec = trend_chart(name, _series([0.5, 0.8])).to_dict()
    assert _line(spec)["encoding"]["y"]["axis"]["format"] == fmt


def test_two_periods_in_one_calendar_year_keep_distinct_labels():
    # 52/53-week years: periods ending 2022-01-01 and 2022-12-31 are both "FY22"
    cols = [pd.Timestamp("2022-12-31"), pd.Timestamp("2022-01-01")]
    df = pd.DataFrame([[1.0, 2.0]], index=["Total Revenue"], columns=cols)
    out = statement_view(df, [])
    assert out.columns.is_unique
    assert list(out.columns) == ["Row", "2022-12", "2022-01"]
    s = pd.Series([0.41, 0.45], index=["2022-01-01", "2022-12-31"])
    spec = trend_chart("Gross Margin", s).to_dict()
    assert _line(spec)["encoding"]["x"]["sort"] == ["2022-01", "2022-12"]


def test_rate_rows_are_percentages():
    assert cell("Tax Rate For Calcs", 0.21) == "21.0%"
