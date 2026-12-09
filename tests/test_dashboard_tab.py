"""Dashboard helpers and tab wiring, run headless with Streamlit's AppTest (no yfinance)."""

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.fundamentals.ratios import RatioResult
from src.ui import dashboard_tab
from src.ui.dashboard_support import format_value, ratio_table, score, statement_table


def test_format_value_by_kind():
    assert format_value("Gross Margin", 0.4567) == "45.7%"
    assert format_value("EPS Growth", 1.123) == "1.12x"
    assert format_value("Treasury Stock", 2.5e9) == "$2.50B"
    assert format_value("Preferred Stock", 0.0) == "$0"
    assert format_value("Adjusted Debt to Equity", 0.456) == "0.46"
    assert format_value("Net Margin", None) == "N/A"


def test_result_comes_from_passed_not_value():
    # A loss-making EPS: no growth value, but still a Fail
    r = RatioResult("EPS Growth", "income", None, "Positive & Growing", False)
    row = ratio_table([r]).iloc[0]
    assert row["Value"] == "N/A"
    assert row["Result"] == "Fail"


def test_score_ignores_na():
    ratios = [
        RatioResult("A", "income", 1.0, "", True),
        RatioResult("B", "income", 1.0, "", False),
        RatioResult("C", "income", None, "", None),
    ]
    assert score(ratios) == (1, 2)


def test_statement_table_dates_and_empty_rows():
    df = pd.DataFrame(
        {pd.Timestamp("2024-09-30"): [1.0, None], pd.Timestamp("2023-09-30"): [2.0, None]},
        index=["Total Revenue", "Empty Row"],
    )
    out = statement_table(df)
    assert list(out.columns) == ["2024-09-30", "2023-09-30"]
    assert list(out.index) == ["Total Revenue"]
    assert statement_table(pd.DataFrame()).empty


def _script():
    from src.ui import dashboard_tab

    dashboard_tab.render()


@pytest.fixture(autouse=True)
def clear_cache():
    dashboard_tab.load_statements.clear()
    dashboard_tab.search_companies.clear()
    yield
    dashboard_tab.load_statements.clear()
    dashboard_tab.search_companies.clear()


def test_bad_ticker_shows_friendly_error(monkeypatch):
    def fail(ticker):
        raise ValueError("No financial statements found")

    monkeypatch.setattr(dashboard_tab, "get_statements", fail)
    at = AppTest.from_function(_script).run()
    assert not at.exception
    assert "Check the symbol" in at.error[0].value


def test_good_ticker_shows_ratios_and_statements(monkeypatch):
    col = [pd.Timestamp("2024-09-30")]
    statements = {
        "income": pd.DataFrame({col[0]: [100.0, 50.0]}, index=["Total Revenue", "Gross Profit"]),
        "balance": pd.DataFrame(),
        "cashflow": pd.DataFrame(),
    }
    monkeypatch.setattr(dashboard_tab, "get_statements", lambda t: statements)
    at = AppTest.from_function(_script).run()
    assert not at.exception
    assert not at.error
    assert len(at.dataframe) == 2  # ratio table + income statement
    # one fiscal period: "not enough periods for trends", empty balance sheet, empty cash flow
    assert len(at.info) == 3


def _one_period():
    col = pd.Timestamp("2024-09-30")
    income = pd.DataFrame({col: [100.0, 50.0]}, index=["Total Revenue", "Gross Profit"])
    return {"income": income, "balance": pd.DataFrame(), "cashflow": pd.DataFrame()}


@pytest.fixture
def loaded(monkeypatch):
    """Records every ticker the dashboard loads; Yahoo search returns Duolingo."""
    calls = []

    def fake_get(ticker):
        calls.append(ticker)
        return _one_period()

    monkeypatch.setattr(dashboard_tab, "get_statements", fake_get)
    monkeypatch.setattr(dashboard_tab, "search_yahoo", lambda text: [("DUOL", "Duolingo, Inc.")])
    return calls


def test_default_loads_aapl(loaded):
    at = AppTest.from_function(_script).run()
    assert not at.exception
    assert loaded[-1] == "AAPL"
    assert at.selectbox(key="picker").value == "AAPL · Apple Inc."


def test_analyze_button_present(loaded):
    at = AppTest.from_function(_script).run()
    assert at.button(key="analyze").label == "Analyze"


def test_suggestion_button_loads_ticker(loaded):
    at = AppTest.from_function(_script).run()
    labels = [b.label for b in at.button if b.key and b.key.startswith("suggest-")]
    assert [lbl.split(" · ")[0] for lbl in labels] == dashboard_tab.SUGGESTED
    at.button(key="suggest-KO").click().run()
    assert not at.exception
    assert loaded[-1] == "KO"
    assert at.selectbox(key="picker").value == "KO · Coca-Cola Company"


def test_listed_pick_loads_ticker(loaded):
    at = AppTest.from_function(_script).run()
    at.selectbox(key="picker").select("BRK-B · Berkshire Hathaway").run()
    assert loaded[-1] == "BRK-B"


def test_off_list_name_shows_did_you_mean(loaded):
    # AppTest can't type a new option into a selectbox, so start the session with
    # "duolingo" already typed and submit it with Analyze (the path Enter takes too).
    at = AppTest.from_function(_script)
    for key, value in {"ticker": "AAPL", "found": {}, "choices": [], "picker": "duolingo"}.items():
        at.session_state[key] = value
    at.run()
    at.button(key="analyze").click().run()
    assert not at.exception
    assert loaded[-1] == "AAPL"  # nothing new loaded yet
    assert any("Did you mean" in c.value for c in at.caption)
    at.button(key="choice-DUOL").click().run()
    assert loaded[-1] == "DUOL"
    assert at.selectbox(key="picker").value == "DUOL · Duolingo, Inc."
    assert not any("Did you mean" in c.value for c in at.caption)
