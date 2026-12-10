"""Issue #19: a stock's ratios as plain text for the prompt, and the ratio search queries."""

from src.rag.stock import (
    FIT_QUERY,
    OVERVIEW_QUERY,
    RatioRow,
    StockContext,
    ratio_queries,
    stock_table,
)

NVDA = StockContext(
    ticker="NVDA",
    name="NVIDIA Corp",
    ratios=(
        RatioRow("Gross Margin", "71.0%", "40% or higher", "Pass"),
        RatioRow("Income Tax Expense", "15.0%", "Current Corporate Tax Rate (~21%)", "Fail"),
        RatioRow("Treasury Stock", "N/A", "Exists", "N/A"),
    ),
)


def test_table_names_the_company_and_lists_every_ratio():
    lines = stock_table(NVDA).splitlines()
    assert "NVIDIA Corp (NVDA)" in lines[0]
    assert lines[1:] == [
        "- Gross Margin: 71.0% (rule: 40% or higher) -> Pass",
        "- Income Tax Expense: 15.0% (rule: Current Corporate Tax Rate (~21%)) -> Fail",
        "- Treasury Stock: N/A (rule: Exists) -> N/A",
    ]


def test_table_uses_ticker_alone_without_a_name():
    stock = StockContext("XYZ", None, NVDA.ratios)
    first = stock_table(stock).splitlines()[0]
    assert "XYZ" in first and "None" not in first and "(" not in first


def test_queries_cover_failed_and_na_ratios_in_order():
    assert ratio_queries(NVDA) == [
        "What does Buffett think about Income Tax Expense?",
        "What does Buffett think about Treasury Stock?",
    ]


def test_all_pass_falls_back_to_the_overview_query():
    stock = StockContext("AAA", "All Pass Inc", (NVDA.ratios[0],))
    assert ratio_queries(stock) == [OVERVIEW_QUERY]
    assert OVERVIEW_QUERY == "What financial ratios does Buffett look at?"


def test_failed_ratios_are_searched_before_na_ones():
    stock = StockContext(
        "X",
        None,
        (
            RatioRow("Gross Margin", "N/A", "40% or higher", "N/A"),
            RatioRow("Preferred Stock", "$20.05B", "None", "Fail"),
        ),
    )
    assert ratio_queries(stock) == [
        "What does Buffett think about Preferred Stock?",
        "What does Buffett think about Gross Margin?",
    ]


def test_many_na_ratios_also_ask_whether_the_rules_fit():
    na = tuple(RatioRow(f"R{i}", "N/A", "", "N/A") for i in range(3))
    queries = ratio_queries(StockContext("JPM", None, na))
    assert queries[0] == FIT_QUERY
    assert FIT_QUERY == "Can Buffett's ratio rules be used for every company?"
    assert FIT_QUERY not in ratio_queries(StockContext("JPM", None, na[:2]))
