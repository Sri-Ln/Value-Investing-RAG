"""Buffett's 14 rules: formula, threshold and pass test. Owner: Fundamentals.

Source of truth: notebooks/WarrenBuffett_Asignment.ipynb ("Warren Buffett's Financial
Statement Rules of Thumb"). Each rule text below is the notebook's wording, checked rule by
rule. The notebook numbers them 1-9 and 11-15 (there is no 10). If anything here disagrees
with the notebook, the notebook wins.

Computation lives in ratios.py; this file holds what each ratio means and how it's judged.
"""

US_CORPORATE_TAX_RATE = 0.21

# name -> (statement, notebook equation, notebook rule text, pass test on the value)
RULES = {
    # ---- INCOME STATEMENT (notebook 1-8)
    "Gross Margin": (
        "income",
        "Gross Profit / Total Revenue",
        "40% or higher",
        lambda v: v >= 0.40,
    ),
    "SG&A Expense Margin": (
        "income",
        "Selling General and Administration / Gross Profit",
        "30% or lower",
        lambda v: v <= 0.30,
    ),
    "R&D Expense Margin": (
        "income",
        "Research And Development / Gross Profit",
        "30% or lower",
        lambda v: v <= 0.30,
    ),
    "Depreciation Margin": (
        "income",
        "Reconciled Depreciation / Gross Profit",
        "10% or lower",
        lambda v: v <= 0.10,
    ),
    "Interest Expense Margin": (
        "income",
        "Interest Expense / Operating Income",
        "15% or lower",
        lambda v: v <= 0.15,
    ),
    # TEAM CHOICE: the notebook's rule is "Current Corporate Tax Rate" with no tolerance.
    # We use the 21% US federal rate and pass anything within 5 percentage points.
    "Income Tax Expense": (
        "income",
        "Tax Provision / Pretax Income",
        "Current Corporate Tax Rate (~21%)",
        lambda v: abs(v - US_CORPORATE_TAX_RATE) <= 0.05,
    ),
    "Net Margin": ("income", "Net Income / Total Revenue", "20% or higher", lambda v: v >= 0.20),
    # Notebook: "Year 2 EPS / Year 1 EPS", e.g. 2024 EPS / 2023 EPS (newest / previous).
    # "Positive" is checked in ratios.py: a zero or negative latest EPS always fails.
    "EPS Growth": (
        "income",
        "Latest Basic EPS / Previous Basic EPS",
        "Positive & Growing",
        lambda v: v > 1,
    ),
    # ---- BALANCE SHEET (notebook 9, 11-14)
    "Cash > Debt": (
        "balance",
        "Cash And Cash Equivalents / Current Debt",
        "More cash than debt",
        lambda v: v > 1,
    ),
    "Adjusted Debt to Equity": (
        "balance",
        "Total Debt / (Total Assets - Total Debt)",
        "< 0.80",
        lambda v: v < 0.80,
    ),
    # No preferred stock reported = none, which is what the rule wants (value 0 -> pass).
    "Preferred Stock": ("balance", "Preferred Stock (amount)", "None", lambda v: v == 0),
    # TEAM INTERPRETATION: the notebook writes "Year 1 / Year 2"; we use newest / previous,
    # the same direction as its EPS example. When the previous year isn't positive the ratio
    # is meaningless (e.g. AAPL's negative retained earnings), so ratios.py returns N/A.
    "Retained Earnings Growth": (
        "balance",
        "Latest Retained Earnings / Previous",
        "Consistent growth",
        lambda v: v > 1,
    ),
    "Treasury Stock": ("balance", "Treasury Stock (amount)", "Exists", lambda v: v > 0),
    # ---- CASH FLOW STATEMENT (notebook 15)
    # yfinance reports CapEx as a negative cash flow, so ratios.py flips the sign.
    "CapEx Margin": (
        "cashflow",
        "Capital Expenditure / Net Income From Continuing Operations",
        "< 25%",
        lambda v: v < 0.25,
    ),
}

PERCENT_RATIOS = {
    "Gross Margin",
    "SG&A Expense Margin",
    "R&D Expense Margin",
    "Depreciation Margin",
    "Interest Expense Margin",
    "Income Tax Expense",
    "Net Margin",
    "CapEx Margin",
}


def evaluate(name: str, value: float | None) -> bool | None:
    """True/False against the rule, or None when the value is missing."""
    if value is None:
        return None
    return bool(RULES[name][3](value))
