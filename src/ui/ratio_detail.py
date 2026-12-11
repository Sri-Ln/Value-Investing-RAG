"""Ratio detail card helpers: source rows, thresholds and the trend chart. Owner: UI.

No Streamlit here, so everything is unit-tested without a browser.
"""

import altair as alt
import pandas as pd

from src.fundamentals.fetch import ALIASES
from src.fundamentals.rules import PERCENT_RATIOS, evaluate
from src.ui.dashboard_support import (
    AMOUNT_RATIOS,
    currency_prefix,
    format_amount,
    format_number,
    format_value,
    result_text,
)

PRIMARY = "#263d97"
HIGHLIGHT = "background-color: #e9edf9; font-weight: 600"
STATEMENT_NAMES = {
    "income": "Income statement",
    "balance": "Balance sheet",
    "cashflow": "Cash flow",
}

# Ratio -> (statement, the ALIASES items ratios.py reads for it)
RATIO_INPUTS = {
    "Gross Margin": ("income", ["gross_profit", "revenue"]),
    "SG&A Expense Margin": ("income", ["sga", "gross_profit"]),
    "R&D Expense Margin": ("income", ["rnd", "gross_profit"]),
    "Depreciation Margin": ("income", ["depreciation", "gross_profit"]),
    "Interest Expense Margin": ("income", ["interest", "operating_income"]),
    "Income Tax Expense": ("income", ["tax", "pretax"]),
    "Net Margin": ("income", ["net_income", "revenue"]),
    "EPS Growth": ("income", ["eps"]),
    "Cash > Debt": ("balance", ["cash", "current_debt"]),
    "Adjusted Debt to Equity": ("balance", ["total_debt", "total_assets"]),
    "Preferred Stock": ("balance", ["preferred"]),
    "Retained Earnings Growth": ("balance", ["retained"]),
    "Treasury Stock": ("balance", ["treasury"]),
    "CapEx Margin": ("cashflow", ["capex", "cf_net_income"]),
}

# Ratio -> (line, upper line for a band) drawn on the chart. Checked against rules.py in tests.
THRESHOLDS = {
    "Gross Margin": (0.40, None),
    "SG&A Expense Margin": (0.30, None),
    "R&D Expense Margin": (0.30, None),
    "Depreciation Margin": (0.10, None),
    "Interest Expense Margin": (0.15, None),
    "Income Tax Expense": (0.16, 0.26),  # 21% +/- 5 points
    "Net Margin": (0.20, None),
    "EPS Growth": (1.0, None),
    "Cash > Debt": (1.0, None),
    "Adjusted Debt to Equity": (0.80, None),
    "Retained Earnings Growth": (1.0, None),
    "CapEx Margin": (0.25, None),
}


def used_rows(df: pd.DataFrame | None, items: list[str]) -> list[str | None]:
    """The row label this company reports for each item: the first alias found, like get_row."""
    if df is None or df.empty:
        return [None] * len(items)
    return [next((a for a in ALIASES[i] if a in df.index), None) for i in items]


def fy_label(period) -> str:
    """'2026-09-30' -> 'FY26' (the year the fiscal period ends)."""
    return "FY" + str(period)[2:4]


def fy_labels(periods) -> list[str]:
    """FY labels, or year-month for all when two periods end in the same calendar year
    (52/53-week fiscal years), so columns and chart points stay distinct."""
    labels = [fy_label(p) for p in periods]
    if len(set(labels)) < len(labels):
        return [str(p)[:7] for p in periods]
    return labels


def pass_count(name: str, series: pd.Series) -> tuple[int, int]:
    """(years that pass, years with a value)."""
    years = series.dropna()
    return sum(bool(evaluate(name, v)) for v in years), len(years)


def cell(label: str, value, currency: str = "USD") -> str:
    """A statement value as text: an amount, EPS with two decimals, or a share count."""
    if value is None or pd.isna(value):
        return "—"
    if "Rate" in label:  # e.g. Tax Rate For Calcs
        return f"{value:.1%}"
    if "EPS" in label:
        return f"{currency_prefix(currency)}{value:.2f}"
    if "Share" in label or "Number" in label:
        return format_number(value) + " shares"
    return format_amount(value, currency)


def statement_view(df: pd.DataFrame, pinned: list[str], currency: str = "USD") -> pd.DataFrame:
    """Statement as text with a Row column; pinned rows first, empty rows dropped."""
    df = df.dropna(how="all")
    pinned = [r for r in pinned if r in df.index]
    df = pd.concat([df.loc[pinned], df.drop(index=pinned)])
    out = pd.DataFrame(
        [[cell(label, v, currency) for v in row] for label, row in df.iterrows()],
        columns=fy_labels(df.columns),
    )
    out.insert(0, "Row", list(df.index))
    return out


def zero_every_year(series: pd.Series) -> bool:
    """At least 2 years, all 0: e.g. no preferred stock (not reported counts as 0)."""
    s = series.dropna()
    return len(s) >= 2 and bool((s == 0).all())


def trend_chart(name: str, series: pd.Series, currency: str = "USD") -> alt.LayerChart | None:
    """Line of the ratio by fiscal year with Buffett's line dashed. None under 2 years, and
    None for 0 every year without a threshold line: nothing to show, and the axis read "$NaN"."""
    s = series.dropna()
    if len(s) < 2 or (name not in THRESHOLDS and zero_every_year(s)):
        return None
    data = pd.DataFrame(
        {
            "fy": fy_labels(s.index),
            "period": [str(p)[:10] for p in s.index],
            "value": s.values,
            "shown": [format_value(name, v, currency) for v in s.values],
            "result": [result_text(evaluate(name, v)) for v in s.values],
        }
    )
    title = None
    if name in PERCENT_RATIOS:
        y_axis = alt.Axis(format=".0%")
    elif name in AMOUNT_RATIOS:  # $2G -> $2B; other currencies: plain 2B, code in the title
        usd = currency == "USD"
        y_axis = alt.Axis(format="$~s" if usd else "~s", labelExpr="replace(datum.label, 'G', 'B')")
        title = None if usd else currency
    else:  # plain ratios and multiples: 0.8, 1.25
        y_axis = alt.Axis(format=".2~f")
    y_axis.title, y_axis.gridColor = title, "#eef0f4"
    # Explicit year order: Streamlit reuses the chart between companies and would otherwise
    # append years the previous company didn't have at the end.
    order = list(data["fy"])
    base = alt.Chart(data).encode(
        x=alt.X("fy:O", sort=order, axis=alt.Axis(labelAngle=0, title=None, domain=False))
    )
    layers = []
    if name in THRESHOLDS:
        low, high = THRESHOLDS[name]
        lines = pd.DataFrame({"y": [low] if high is None else [low, high]})
        layers.append(
            alt.Chart(lines).mark_rule(strokeDash=[4, 4], color="#8a8f9c").encode(y="y:Q")
        )
    line = base.mark_line(color=PRIMARY, strokeWidth=2).encode(y=alt.Y("value:Q", axis=y_axis))
    points = base.mark_point(filled=True, size=70, color=PRIMARY).encode(
        y="value:Q",
        tooltip=[
            alt.Tooltip("period:N", title="Period end"),
            alt.Tooltip("shown:N", title=name),
            alt.Tooltip("result:N", title="Rule"),
        ],
    )
    return alt.layer(*layers, line, points).properties(height=220).configure_view(strokeWidth=0)
