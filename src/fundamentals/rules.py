"""Thresholds + pass/fail logic. Owner: Fundamentals.

Rules and wording come from Prof's Buffett assignment notebook ("Warren Buffett's
Financial Statement Rules of Thumb"). If anything here disagrees with it, the notebook wins.
"""
US_CORPORATE_TAX_RATE = 0.21

# name -> (statement, rule shown to the user, pass test on the value)
RULES = {
    "Gross Margin": ("income", ">= 40%", lambda v: v >= 0.40),
    "SG&A Expense Margin": ("income", "<= 30%", lambda v: v <= 0.30),
    "R&D Expense Margin": ("income", "<= 30%", lambda v: v <= 0.30),
    "Depreciation Margin": ("income", "<= 10%", lambda v: v <= 0.10),
    "Interest Expense Margin": ("income", "<= 15%", lambda v: v <= 0.15),
    # Prof's rule: "Current Corporate Tax Rate". Team choice: within 5 points of 21%.
    "Income Tax Expense": ("income", "~ 21%", lambda v: abs(v - US_CORPORATE_TAX_RATE) <= 0.05),
    "Net Margin": ("income", ">= 20%", lambda v: v >= 0.20),
    "EPS Growth": ("income", "> 1 (growing)", lambda v: v > 1),
    "Cash > Debt": ("balance", "> 1", lambda v: v > 1),
    "Adjusted Debt to Equity": ("balance", "< 0.80", lambda v: v < 0.80),
    "Preferred Stock": ("balance", "None", lambda v: v == 0),
    "Retained Earnings Growth": ("balance", "> 1 (growing)", lambda v: v > 1),
    "Treasury Stock": ("balance", "Exists", lambda v: v > 0),
    "CapEx Margin": ("cashflow", "< 25%", lambda v: v < 0.25),
}

PERCENT_RATIOS = {
    "Gross Margin", "SG&A Expense Margin", "R&D Expense Margin", "Depreciation Margin",
    "Interest Expense Margin", "Income Tax Expense", "Net Margin", "CapEx Margin",
}


def evaluate(name: str, value: float | None) -> bool | None:
    """True/False against the rule, or None when the value is missing."""
    if value is None:
        return None
    return bool(RULES[name][2](value))
