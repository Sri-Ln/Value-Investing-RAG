"""Issue #19: a stock's ratios as plain text for the prompt, and the ratio search queries."""

from src.rag.stock import OVERVIEW_QUERY, RatioRow, StockContext, ratio_queries, stock_table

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
