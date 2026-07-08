from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Make every helper in ``tools_augmented.py`` callable by a *smolagents*
`ToolCallingAgent`.  Each public helper is wrapped with the
``@smolagents.tools.tool`` decorator which inspects the function *signature*
AND its *docstring* in order to auto-generate a JSON schema that is sent to the
LLM.  The docstring therefore **must** describe *every* argument – otherwise
`smolagents` raises a `DocstringParsingException`.

The list ``TOOLS`` is what ``agent_runner.py`` imports and passes to the
agent.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (already implemented).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_non_cash_categories,
    list_all_categories,
    get_expense_amount,
    get_total_operating_expense,
    sum_expenses_for_categories,
    compute_percentage,
    get_interest_expense,  # distractor
    describe_category,     # distractor
)

###############################################################################
# Wrapped versions exposed to the LLM agent
###############################################################################


@_make_tool
def list_non_cash_categories_tool() -> List[str]:
    """Return every expense category flagged as *non-cash*.

    Returns:
        List[str]: A list containing every category name whose
        ``is_non_cash`` flag equals ``1`` (e.g., ``["depreciation"]``).
    """

    return list_non_cash_categories()


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return **all** defined expense-category names, sorted alphabetically.

    Returns:
        List[str]: All category names present in the database – includes many
        irrelevant (cash) categories that may serve as distractors.
    """

    return list_all_categories()


@_make_tool
def get_expense_amount_tool(category: str, year: int) -> float:  # noqa: D401 – imperative mood
    """Fetch the amount (in millions of USD) for a *category* in a *year*.

    Args:
        category (str): Expense-category name (case-insensitive), e.g.
            "depreciation", "fuel".
        year (int): Fiscal year of interest, e.g. ``2014``.

    Returns:
        float: Dollar amount (in **millions**) recorded for the supplied inputs.
    """

    return get_expense_amount(category, year)


@_make_tool
def get_total_operating_expense_tool(year: int) -> float:
    """Return *total* operating expenses (in millions USD) for a fiscal year.

    Args:
        year (int): Fiscal year, e.g. ``2014``.

    Returns:
        float: Total operating-expense figure for the supplied year
        (expressed in millions of USD).
    """

    return get_total_operating_expense(year)


@_make_tool
def sum_expenses_for_categories_tool(categories: List[str], year: int) -> float:
    """Return the combined amount for several *categories* in a given *year*.

    Args:
        categories (List[str]): A list of expense-category names to aggregate.
        year (int): Fiscal year for which the aggregation is performed.

    Returns:
        float: Sum of the specified category amounts (millions USD).
    """

    return sum_expenses_for_categories(categories, year)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float) -> float:
    """Compute ``numerator / denominator`` and express the result as a percent.

    Args:
        numerator (float): Value that will form the **top** of the fraction.
        denominator (float): Value that will form the **bottom** of the
            fraction.  Must be non-zero.

    Returns:
        float: Percentage representation – *not* formatted with a "%" sign.
    """

    return compute_percentage(numerator, denominator)


# ----------------------------- Distractor tools -----------------------------


@_make_tool
def get_interest_expense_tool(year: int) -> float:
    """Return the *interest* expense for a fiscal year.

    Args:
        year (int): Fiscal year, e.g. ``2014``.

    Returns:
        float: Interest expense recorded for the year (millions USD).
    """

    return get_interest_expense(year)


@_make_tool
def describe_category_tool(category: str) -> str:
    """State whether an expense *category* is cash or non-cash.

    Args:
        category (str): Expense-category name to describe.

    Returns:
        str: Human-readable sentence indicating the cash/non-cash status.
    """

    return describe_category(category)


# ---------------------------------------------------------------------------
# Exported list of tool callables
# ---------------------------------------------------------------------------

TOOLS = [
    list_non_cash_categories_tool,
    list_all_categories_tool,
    get_expense_amount_tool,
    get_total_operating_expense_tool,
    sum_expenses_for_categories_tool,
    compute_percentage_tool,
    get_interest_expense_tool,  # distractor
    describe_category_tool,     # distractor
]