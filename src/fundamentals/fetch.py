"""yfinance wrappers. Owner: Fundamentals. No Streamlit imports here."""
import pandas as pd


def get_statements(ticker: str) -> dict[str, pd.DataFrame]:
    """Keys: "income", "balance", "cashflow". Columns are fiscal periods, newest first.

    TODO: replace with yf.Ticker(ticker).financials / .balancesheet / .cashflow.
    """
    return {"income": pd.DataFrame(), "balance": pd.DataFrame(), "cashflow": pd.DataFrame()}
