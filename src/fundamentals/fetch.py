"""yfinance wrappers. Owner: Fundamentals. No Streamlit imports here."""
import pandas as pd


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """Drop empty periods and sort columns newest first."""
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.dropna(axis=1, how="all")
    return df[sorted(df.columns, reverse=True)]


def get_statements(ticker: str) -> dict[str, pd.DataFrame]:
    """Keys: "income", "balance", "cashflow". Columns are fiscal periods, newest first.

    Raises ValueError when yfinance has no statements for the ticker.
    """
    import yfinance as yf

    t = yf.Ticker(ticker.strip().upper())
    statements = {
        "income": _clean(t.financials),
        "balance": _clean(t.balancesheet),
        "cashflow": _clean(t.cashflow),
    }
    if all(df.empty for df in statements.values()):
        raise ValueError(f"No financial statements found for '{ticker}'.")
    return statements
