"""Per-period ratio history for trend charts (#20). Owner: Fundamentals.

Built only on the agreed interface: compute_ratios() is unchanged. Columns are
compared by position (newest first), so calling compute_ratios() on statements
with the newest i periods dropped gives the ratios as of period i. Growth ratios
need a previous period, so the oldest period shows them as missing.
"""

import pandas as pd

from src.fundamentals.ratios import compute_ratios

STATEMENT_KEYS = ("income", "balance", "cashflow")


def _periods(statements: dict[str, pd.DataFrame]) -> list:
    """Period labels (newest first) from the first non-empty statement."""
    for key in STATEMENT_KEYS:
        df = statements.get(key)
        if df is not None and not df.empty:
            return [str(c)[:10] for c in df.columns]
    return []


def ratio_history(statements: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per fiscal period (oldest first), one column per ratio.

    Values are floats, or NaN where a ratio can't be computed for that period.
    Returns an empty DataFrame when there are no statements.
    """
    periods = _periods(statements)
    rows = {}
    for i, period in enumerate(periods):
        sliced = {
            key: (df.iloc[:, i:] if df is not None and not df.empty else pd.DataFrame())
            for key, df in ((k, statements.get(k)) for k in STATEMENT_KEYS)
        }
        rows[period] = {r.name: r.value for r in compute_ratios(sliced)}
    if not rows:
        return pd.DataFrame()
    history = pd.DataFrame.from_dict(rows, orient="index").astype(float)
    return history.iloc[::-1]  # oldest first, so charts read left to right
