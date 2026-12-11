"""Scorecard tiles for the dashboard (#20). Owner: UI."""

import streamlit as st

from src.fundamentals.ratios import RatioResult


def scorecard_counts(ratios: list[RatioResult]) -> dict[str, int]:
    """Pass / Fail / N/A counts. N/A means the rule couldn't be evaluated."""
    return {
        "Pass": sum(r.passed is True for r in ratios),
        "Fail": sum(r.passed is False for r in ratios),
        "N/A": sum(r.passed is None for r in ratios),
    }


def render_scorecard(ratios: list[RatioResult]) -> None:
    """Four bordered tiles. Label and number tinted with Streamlit's markdown colors (no CSS)."""
    counts = scorecard_counts(ratios)
    checked = counts["Pass"] + counts["Fail"]
    tiles = [
        ("Rules passed", f"{counts['Pass']} / {checked}" if checked else "N/A", "primary"),
        ("Pass", counts["Pass"], "green"),
        ("Fail", counts["Fail"], "red"),
        ("N/A", counts["N/A"], "gray"),
    ]
    cols = st.columns([3, 2, 2, 2], gap="small")  # "Rules passed" needs the room
    for col, (label, value, color) in zip(cols, tiles, strict=True):
        with col.container(border=True, gap=None):
            st.markdown(f":{color}[{label}]")
            st.subheader(f":{color}[{value}]", anchor=False)  # anchor=False: no link icon
    # Always shown, so the tile row has the same height for every company
    st.caption(coverage_note(counts, len(ratios)))


def coverage_note(counts: dict[str, int], total: int) -> str:
    """Why "Rules passed" counts only checked rules: N/A is neither a pass nor a fail."""
    missing = counts["N/A"]
    if not missing:
        return f"All {total} rules could be checked."
    # "rules" belongs to the total, so it stays plural; the verb follows the missing count
    verb = "it doesn't" if missing == 1 else "they don't"
    return (
        f"{missing} of {total} rules couldn't be checked (data not reported or ratio not "
        f"calculable), so {verb} count toward the score."
    )
