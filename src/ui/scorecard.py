"""Scorecard and ratio trend charts for the dashboard (#20). Owner: UI."""

import pandas as pd
import streamlit as st

from src.fundamentals.history import ratio_history
from src.fundamentals.ratios import RatioResult


def scorecard_counts(ratios: list[RatioResult]) -> dict[str, int]:
    """Pass / Fail / N/A counts. N/A means the rule couldn't be evaluated."""
    return {
        "Pass": sum(r.passed is True for r in ratios),
        "Fail": sum(r.passed is False for r in ratios),
        "N/A": sum(r.passed is None for r in ratios),
    }


def render_scorecard(ratios: list[RatioResult]) -> None:
    counts = scorecard_counts(ratios)
    checked = counts["Pass"] + counts["Fail"]
    cols = st.columns(4)
    cols[0].metric("Rules passed", f"{counts['Pass']} / {checked}" if checked else "N/A")
    cols[1].metric("Pass", counts["Pass"])
    cols[2].metric("Fail", counts["Fail"])
    cols[3].metric("N/A", counts["N/A"])


def render_trends(statements: dict[str, pd.DataFrame], ratios: list[RatioResult]) -> None:
    """One small line chart per ratio across fiscal periods, with its rule as a caption."""
    history = ratio_history(statements)
    if history.empty or len(history) < 2:
        st.info("Not enough fiscal periods to show trends for this company.")
        return

    st.subheader("Ratio trends by fiscal year")
    rules = {r.name: r.rule for r in ratios}
    cols = st.columns(2)
    for i, name in enumerate(history.columns):
        series = history[name].dropna()
        with cols[i % 2]:
            st.markdown(f"**{name}**")
            if len(series) < 2:
                st.caption(f"Rule: {rules.get(name, '')} · not enough data to chart")
            else:
                st.line_chart(series.rename(name), height=180)
                st.caption(f"Rule: {rules.get(name, '')}")
