from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Creates the list of *smolagents* compatible tools that the evaluation script
(agent_runner.py) will import.  Each public function from ``tools_augmented``
gets wrapped with ``@_make_tool`` so that the LLM can call it during
reasoning.

The wrappers do **not** add new logic – they simply delegate to the original
implementation while providing parameter/return-value documentation that the
`smolagents` library requires for automatic schema generation.
"""

from typing import List

from tools_augmented import (
    list_available_fiscal_years,
    get_interest_expense_for_quarter,
    get_all_quarterly_interest_expenses,
    aggregate_interest_expense_for_year,
    calculate_percentage_change,
    # supplementary / distraction helpers
    get_metric_names,
    get_metric_value,
    calculate_metric_growth,
    get_random_financial_tip,
)

from smolagents.tools import tool as _make_tool  # decorator alias

# ──────────────────────────────────────────────────────────────────────────────
# Core tools – necessary to reach the correct answer
# ──────────────────────────────────────────────────────────────────────────────


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return every fiscal year that exists in the synthetic finance database.

    Returns:
        List[int]: Sorted list of available fiscal years, e.g. ``[2004, 2005, …]``.
    """

    return list_available_fiscal_years()


@_make_tool
def get_interest_expense_for_quarter_tool(year: int, quarter: int) -> float:
    """Return Ball Corp.'s interest expense for a specific **quarter**.

    Args:
        year (int): Fiscal year (e.g., ``2005``).
        quarter (int): Quarter number (``1`` – ``4``).

    Returns:
        float: Interest expense (in millions of USD) for the requested period.
    """

    return get_interest_expense_for_quarter(year, quarter)


@_make_tool
def get_all_quarterly_interest_expenses_tool(year: int) -> List[float]:
    """Return the four quarterly interest-expense figures for the given year.

    Args:
        year (int): Fiscal year whose Q1–Q4 numbers are needed.

    Returns:
        List[float]: Exactly four floats ordered chronologically (millions USD).
    """

    return get_all_quarterly_interest_expenses(year)


@_make_tool
def aggregate_interest_expense_for_year_tool(year: int) -> float:
    """Sum the quarterly interest expenses to obtain the **annual** total.

    Args:
        year (int): Fiscal year of interest (e.g., ``2006``).

    Returns:
        float: Total interest expense for the fiscal year (millions USD).
    """

    return aggregate_interest_expense_for_year(year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from ``old_value`` to ``new_value``.

    Args:
        old_value (float): Baseline value.
        new_value (float): Comparison value.

    Returns:
        float: Percent change (e.g., ``15.5`` represents **15.5 %** increase).
    """

    return calculate_percentage_change(old_value, new_value)


# ──────────────────────────────────────────────────────────────────────────────
# Supplementary / distraction tools – *not* required for the optimal answer
# ──────────────────────────────────────────────────────────────────────────────


@_make_tool
def get_metric_names_tool() -> List[str]:
    """Return a list of other (mostly irrelevant) metric names stored.

    Returns:
        List[str]: Alphabetically sorted metric names present in the DB.
    """

    return get_metric_names()


@_make_tool
def get_metric_value_tool(year: int, metric_name: str) -> float:
    """Fetch the value of a specific metric for the chosen year.

    Args:
        year (int): Fiscal year.
        metric_name (str): Name as returned by ``get_metric_names_tool``.

    Returns:
        float: Metric value (units vary; irrelevant to the main task).
    """

    return get_metric_value(year, metric_name)


@_make_tool
def calculate_metric_growth_tool(metric_name: str, year1: int, year2: int) -> float:
    """Calculate percentage growth in an arbitrary metric between two years.

    Args:
        metric_name (str): Metric whose growth is to be evaluated.
        year1 (int): Starting fiscal year.
        year2 (int): Ending fiscal year.

    Returns:
        float: Percentage change for the metric.
    """

    return calculate_metric_growth(metric_name, year1, year2)


@_make_tool
def get_random_financial_tip_tool() -> str:
    """Return a random personal-finance tip (purely for distraction)."""

    return get_random_financial_tip()


# ──────────────────────────────────────────────────────────────────────────────
# Public export consumed by ``agent_runner.py``
# ──────────────────────────────────────────────────────────────────────────────

TOOLS = [
    # Core tools
    list_available_fiscal_years_tool,
    get_interest_expense_for_quarter_tool,
    get_all_quarterly_interest_expenses_tool,
    aggregate_interest_expense_for_year_tool,
    calculate_percentage_change_tool,
    # Extras / noise
    get_metric_names_tool,
    get_metric_value_tool,
    calculate_metric_growth_tool,
    get_random_financial_tip_tool,
]
