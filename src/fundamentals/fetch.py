"""yfinance wrappers + the one row-lookup helper. Owner: Fundamentals.

No Streamlit and no caching here (caching lives in src/ui/dashboard_tab.py).
"""

import pandas as pd

# Known yfinance row names per item; the first one found is used.
# Dollar rows only: e.g. "Treasury Shares Number" is a share count, so it's not an alias.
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
    # EPS estimate inputs, for when yfinance returns no EPS rows (see ratios.estimate_eps)
    "common_net_income": ["Net Income Common Stockholders"],
    "shares": ["Ordinary Shares Number"],
    "cash": ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"],
    "current_debt": ["Current Debt", "Current Debt And Capital Lease Obligation"],
    "total_debt": ["Total Debt"],
    "total_assets": ["Total Assets"],
    "preferred": ["Preferred Stock", "Preferred Stock Equity"],
    "retained": ["Retained Earnings"],
    "treasury": ["Treasury Stock"],
    "capex": ["Capital Expenditure"],
    "cf_net_income": ["Net Income From Continuing Operations", "Net Income"],
}


def get_row(df: pd.DataFrame | None, item: str) -> pd.Series | None:
    """The one row lookup: try each alias for `item`. None if the company doesn't report it."""
    if df is None or df.empty:
        return None
    for name in ALIASES[item]:
        if name in df.index:
            return df.loc[name].astype(float)
    return None


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """Drop empty periods and sort columns newest first (compared by position, never by date)."""
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.dropna(axis=1, how="all")
    return df[sorted(df.columns, reverse=True)]


def get_statements(ticker: str) -> dict[str, pd.DataFrame]:
    """Keys: "income", "balance", "cashflow". Columns are fiscal periods, newest first.

    Raises ValueError for an invalid ticker or one with no statements.
    """
    symbol = (ticker or "").strip().upper()
    if not symbol:
        raise ValueError("Ticker is empty.")

    import yfinance as yf

    try:
        t = yf.Ticker(symbol)
        statements = {
            "income": _clean(t.financials),
            "balance": _clean(t.balancesheet),
            "cashflow": _clean(t.cashflow),
        }
    except Exception as e:
        raise ValueError(f"Could not load financial statements for '{symbol}': {e}") from e
    if all(df.empty for df in statements.values()):
        raise ValueError(f"No financial statements found for '{symbol}'. Check the ticker.")
    return statements


def get_currency(ticker: str) -> str | None:
    """The currency the statements are reported in (e.g. "TWD" for TSM), or None if unknown.

    yfinance only has it in Ticker.info ("financialCurrency"); the statement tables carry none.
    Never raises: a failed lookup must not break the dashboard.
    """
    symbol = (ticker or "").strip().upper()
    if not symbol:
        return None
    try:
        import yfinance as yf

        code = yf.Ticker(symbol).info.get("financialCurrency")
    except Exception:
        return None
    return code.strip().upper() if isinstance(code, str) and code.strip() else None
