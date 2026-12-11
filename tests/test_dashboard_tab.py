"""Dashboard helpers and tab wiring, run headless with Streamlit's AppTest (no yfinance)."""

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.fundamentals.ratios import RatioResult
from src.ui import dashboard_tab
from src.ui.dashboard_support import (
    format_amount,
    format_value,
    ratio_table,
    score,
    statement_table,
)


def test_format_value_by_kind():
    assert format_value("Gross Margin", 0.4567) == "45.7%"
    assert format_value("EPS Growth", 1.123) == "1.12x"
    assert format_value("Treasury Stock", 2.5e9) == "$2.50B"
    assert format_value("Preferred Stock", 0.0) == "$0"
    assert format_value("Adjusted Debt to Equity", 0.456) == "0.46"
    assert format_value("Net Margin", None) == "N/A"


def test_format_amount_uses_the_reporting_currency():
    assert format_amount(3.809e12) == "$3.81T"
    assert format_amount(3.809e12, "TWD") == "TWD 3.81T"
    assert format_amount(-2.5e9) == "-$2.50B"
    assert format_amount(-2.5e9, "TWD") == "-TWD 2.50B"
    assert format_value("Treasury Stock", 2.5e9, "EUR") == "EUR 2.50B"
    assert format_value("Gross Margin", 0.4567, "TWD") == "45.7%"  # ratios have no currency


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
def no_index_build(monkeypatch):
    """The dashboard starts the chatbot's index build; tests never build it."""
    calls = []
    monkeypatch.setattr(dashboard_tab, "start_warmup", lambda: calls.append(1))
    return calls


@pytest.fixture(autouse=True)
def no_currency_lookup(monkeypatch):
    """No network: the reporting currency is unknown (shown as US dollars) unless a test sets it."""
    monkeypatch.setattr(dashboard_tab, "get_currency", lambda t: None)


@pytest.fixture(autouse=True)
def clear_cache():
    dashboard_tab.load_statements.clear()
    dashboard_tab.load_currency.clear()
    dashboard_tab.search_companies.clear()
    yield
    dashboard_tab.load_statements.clear()
    dashboard_tab.load_currency.clear()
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
    assert len(at.dataframe) == 3  # ratio table, Gross Margin's source rows, income statement
    assert any("Not enough years" in c.value for c in at.caption)  # one fiscal period


def _three_periods():
    cols = [pd.Timestamp(f"{y}-09-30") for y in (2025, 2024, 2023)]
    income = pd.DataFrame(
        [[400.0, 380.0, 360.0], [180.0, 170.0, 150.0]],
        index=["Total Revenue", "Gross Profit"],
        columns=cols,
    )
    balance = pd.DataFrame(
        [[60.0, 50.0, 40.0], [20.0, 25.0, 30.0]],
        index=["Cash And Cash Equivalents", "Current Debt"],
        columns=cols,
    )
    return {"income": income, "balance": balance, "cashflow": pd.DataFrame()}


def _detail_app(monkeypatch, picked=None):
    monkeypatch.setattr(dashboard_tab, "get_statements", lambda t: _three_periods())
    at = AppTest.from_function(_script)
    if picked is not None:
        at.session_state["picked"] = picked
    return at.run()


def _text(at):
    return " ".join(m.value for m in [*at.markdown, *at.caption, *at.subheader, *at.info])


def test_heading_and_summary_tiles(monkeypatch):
    at = _detail_app(monkeypatch)
    assert not at.exception
    text = _text(at)
    assert "Apple Inc. (AAPL)" in text
    for label in ("Rules passed", "Pass", "Fail", "N/A"):
        assert f"[{label}]" in text


def test_default_detail_is_gross_margin_on_income_statement(monkeypatch):
    at = _detail_app(monkeypatch)
    text = _text(at)
    assert "Gross Margin" in text and "How it's calculated" in text
    assert at.session_state["stmt-pick"] == "Income statement"
    assert len(at.dataframe) == 3  # ratio table, source rows, statement


def test_picked_ratio_switches_card_and_statement(monkeypatch):
    names = [r for r in dashboard_tab.RATIO_INPUTS]
    at = _detail_app(monkeypatch, picked=names.index("Cash > Debt"))
    assert not at.exception
    assert "Cash > Debt" in _text(at)
    assert at.session_state["stmt-pick"] == "Balance sheet"


def test_ratio_on_missing_statement_says_not_reported(monkeypatch):
    names = [r for r in dashboard_tab.RATIO_INPUTS]
    at = _detail_app(monkeypatch, picked=names.index("CapEx Margin"))
    assert not at.exception
    text = _text(at)
    assert "Not reported by AAPL" in text
    assert "No cash flow reported" in text


def test_preferred_stock_not_reported_has_no_chart_or_years_note(monkeypatch):
    # #52: "not reported" counts as 0 every year; no "$NaN" chart, no "Not enough years"
    names = list(dashboard_tab.RATIO_INPUTS)
    assert _detail_app(monkeypatch).get("vega_lite_chart")  # Gross Margin: the check can see one
    at = _detail_app(monkeypatch, picked=names.index("Preferred Stock"))
    assert not at.exception
    assert not at.get("vega_lite_chart")
    text = _text(at)
    assert "Not reported by AAPL: Preferred Stock, so it counts as none." in text
    assert "Not enough years" not in text


def test_preferred_stock_reported_as_zero_says_so(monkeypatch):
    statements = _three_periods()
    statements["balance"].loc["Preferred Stock"] = [0.0, 0.0, 0.0]
    monkeypatch.setattr(dashboard_tab, "get_statements", lambda t: statements)
    at = AppTest.from_function(_script)
    at.session_state["picked"] = list(dashboard_tab.RATIO_INPUTS).index("Preferred Stock")
    at.run()
    assert not at.exception
    assert not at.get("vega_lite_chart")
    text = _text(at)
    assert "0 in every year, so there's no trend to draw." in text
    assert "Not enough years" not in text


def test_estimated_eps_shows_its_inputs(monkeypatch):
    statements = _three_periods()
    statements["income"].loc["Net Income Common Stockholders"] = [120.0, 100.0, 90.0]
    statements["balance"].loc["Ordinary Shares Number"] = [10.0, 10.0, 10.0]
    monkeypatch.setattr(dashboard_tab, "get_statements", lambda t: statements)
    at = AppTest.from_function(_script)
    at.session_state["picked"] = list(dashboard_tab.RATIO_INPUTS).index("EPS Growth")
    at.run()
    assert not at.exception
    text = _text(at)
    assert "doesn't report EPS for AAPL, so it's estimated" in text
    assert "Not reported by AAPL" not in text
    rows = at.dataframe[1].value["Row"].tolist()  # the card's source rows
    assert rows == ["Net Income Common Stockholders", "Ordinary Shares Number", "EPS (estimated)"]
    assert at.session_state["stmt-pick"] == "Income statement"


def test_coverage_note_and_disclaimer_footer(monkeypatch):
    text = _text(_detail_app(monkeypatch))
    assert "couldn't be checked" in text
    assert "not investment advice" in text


def _statement_text(at):
    return " ".join(str(v) for df in at.dataframe for v in df.value.to_numpy().ravel())


def test_non_usd_company_shows_its_currency_and_a_note(monkeypatch):
    monkeypatch.setattr(dashboard_tab, "get_currency", lambda t: "TWD")
    at = _detail_app(monkeypatch)
    assert not at.exception
    assert "Amounts are in TWD" in _text(at)
    assert "TWD 400" in _statement_text(at)
    assert "$400" not in _statement_text(at)


def test_usd_company_shows_dollars_and_no_note(monkeypatch):
    at = _detail_app(monkeypatch)
    assert not at.exception
    assert "Amounts are in" not in _text(at)
    assert "$400" in _statement_text(at)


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


def test_off_list_ticker_typed_exactly_shows_its_name(loaded):
    # #42: a ticker outside the built-in list, typed exactly, keeps Yahoo's name
    at = AppTest.from_function(_script)
    for key, value in {"ticker": "AAPL", "found": {}, "choices": [], "picker": "DUOL"}.items():
        at.session_state[key] = value
    at.run()
    at.button(key="analyze").click().run()
    assert not at.exception
    assert loaded[-1] == "DUOL"
    assert "Duolingo, Inc. (DUOL)" in [s.value for s in at.subheader]


def test_returning_to_the_page_keeps_the_company(loaded):
    # Streamlit drops a widget's key while its page isn't shown; ticker survives.
    at = AppTest.from_function(_script)
    for key, value in {"ticker": "KO", "found": {}, "choices": []}.items():
        at.session_state[key] = value
    at.run()
    assert not at.exception
    assert loaded[-1] == "KO"
    assert at.selectbox(key="picker").value == "KO · Coca-Cola Company"


def test_skeleton_and_page_share_the_heading_row_layout(monkeypatch):
    # Streamlit reuses the skeleton's heading row for the real one; different alignments
    # make the company name jump down and back while a new company loads.
    from unittest.mock import MagicMock

    calls = []

    def columns(*args, **kwargs):
        calls.append((args, kwargs))
        return [MagicMock(), MagicMock()]

    monkeypatch.setattr(dashboard_tab.st, "columns", columns)
    monkeypatch.setattr(dashboard_tab.st, "subheader", MagicMock())
    monkeypatch.setattr(dashboard_tab, "render_scorecard", MagicMock())
    monkeypatch.setattr(dashboard_tab, "_ratio_explorer", MagicMock())
    monkeypatch.setattr(dashboard_tab, "_names", lambda: {})
    dashboard_tab._skeleton()
    skeleton_head = calls[0]
    calls.clear()
    dashboard_tab._results("AAPL", _one_period())
    assert calls[0] == skeleton_head


# --- Issue #19: "Chat about TICKER" (attach the stock to the chat) ---------------------------------------


def test_stock_context_formats_each_ratio():
    from src.rag.stock import RatioRow, StockContext
    from src.ui.dashboard_support import stock_context

    ratios = [
        RatioResult("Gross Margin", "income", 0.71, "40% or higher", True),
        RatioResult("Treasury Stock", "balance", None, "Exists", None),
    ]
    assert stock_context("NVDA", "NVIDIA Corp", ratios) == StockContext(
        "NVDA",
        "NVIDIA Corp",
        (
            RatioRow("Gross Margin", "71.0%", "40% or higher", "Pass"),
            RatioRow("Treasury Stock", "N/A", "Exists", "N/A"),
        ),
    )


def _keys(at) -> list[str]:
    return [b.key for b in at.button]


def test_chat_button_sits_right_after_analyze(monkeypatch):
    at = _detail_app(monkeypatch)
    keys = _keys(at)
    assert keys[keys.index("analyze") + 1] == "chat-about"
    button = at.button(key="chat-about")
    assert button.label == "Chat about AAPL"
    assert button.help == (
        "Opens the chatbot with AAPL's ratio results attached. "
        "Answers draw on Buffett's principles from our Q&A dataset."
    )
    assert not any("Ask Buffett" in (b.label or "") for b in at.button)


def test_chat_button_attaches_the_stock_without_asking(monkeypatch):
    at = _detail_app(monkeypatch)
    at.button(key="chat-about").click().run()
    assert not at.exception
    assert at.session_state["stock"].ticker == "AAPL"
    assert at.session_state["stock"].name == "Apple Inc."
    assert len(at.session_state["stock"].ratios) == len(dashboard_tab.RULES)
    assert "pending_question" not in at.session_state


def test_chat_button_replaces_the_previous_stock(monkeypatch):
    from src.rag.stock import StockContext

    monkeypatch.setattr(dashboard_tab, "get_statements", lambda t: _three_periods())
    at = AppTest.from_function(_script)
    at.session_state["stock"] = StockContext("KO", "Coca-Cola", ())
    at.run()
    at.button(key="chat-about").click().run()
    assert at.session_state["stock"].ticker == "AAPL"


def test_no_chat_button_when_the_company_fails_to_load(monkeypatch):
    def fail(ticker):
        raise ValueError("No financial statements found")

    monkeypatch.setattr(dashboard_tab, "get_statements", fail)
    at = AppTest.from_function(_script).run()
    assert not at.exception
    assert "chat-about" not in _keys(at)


def test_no_chat_button_while_did_you_mean_is_open(monkeypatch):
    monkeypatch.setattr(dashboard_tab, "get_statements", lambda t: _three_periods())
    at = AppTest.from_function(_script)
    at.session_state["ticker"] = "AAPL"
    at.session_state["found"] = {}
    at.session_state["choices"] = [("DUOL", "Duolingo, Inc.")]
    at.session_state["query"] = "duo"
    at.run()
    assert not at.exception
    assert "chat-about" not in _keys(at)


def test_dashboard_starts_the_chat_index_build(monkeypatch, no_index_build):
    # So the chat doesn't wait for the Q&A library when the user started on the dashboard
    at = _detail_app(monkeypatch)
    assert not at.exception
    assert no_index_build


def test_skeleton_heading_has_only_the_company_name(monkeypatch):
    # The button moved to the search row, so the heading column holds just the name
    from streamlit.delta_generator import DeltaGenerator

    sizes = []
    real = DeltaGenerator.skeleton

    def spy(self, height=None, *, width="stretch"):
        sizes.append((height, width))
        return real(self, height, width=width)

    monkeypatch.setattr(DeltaGenerator, "skeleton", spy)
    dashboard_tab._skeleton()  # bare mode: no app needed to record the placeholder sizes
    assert sizes[:2] == [(40, "stretch"), (142, "stretch")]  # name, then the tiles
