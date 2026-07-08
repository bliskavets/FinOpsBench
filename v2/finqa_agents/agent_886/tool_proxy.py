from __future__ import annotations

"""tool_proxy.py – wraps the helpers inside *tools_augmented.py* so that they
can be consumed by HuggingFace's *smolagents* library.

Every wrapper is decorated with ``@_make_tool`` which converts a plain Python
function into a *smolagents* Tool instance that exposes a JSON schema derived
from the function signature **and** its docstring.  The docstring **must**
contain a description for every parameter, otherwise *smolagents* will raise a
DocstringParsingException.  The previous version was missing such detailed
parameter docs – this revision fixes that issue.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific primitives (the actual business logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    get_category_id,
    list_years_with_quarterly_data,
    get_quarterly_expenses,
    get_annual_expense,
    compute_simple_average,
    get_total_expenses_for_year,
    get_random_financial_fact,
)

###############################################################################
# Primary – useful for the shortest correct reasoning path
###############################################################################


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return an alphabetically-sorted list of available expense categories.

    Returns:
        List[str]: A list such as ``["CAPEX", "OPEX", "R&D", "SG&A"]``.
    """

    return list_expense_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401, ANN001
    """Translate a category *name* to its internal numeric identifier.

    Args:
        category_name: Human-readable label, e.g. ``"CAPEX"``.

    Returns:
        int: The primary-key ID of that category in the ``categories`` table.
    """

    return get_category_id(category_name)


@_make_tool
def list_years_with_quarterly_data_tool() -> List[int]:
    """List all fiscal years for which *any* quarterly expense records exist.

    Returns:
        List[int]: Sorted list of four-digit years, e.g. ``[2014, 2015, 2016]``.
    """

    return list_years_with_quarterly_data()


@_make_tool
def get_quarterly_expenses_tool(year: int, category_name: str) -> List[Tuple[int, int]]:  # noqa: ANN001,E501
    """Retrieve quarterly amounts for a given year & category.

    Args:
        year: Fiscal year of interest, e.g. ``2016``.
        category_name: Expense category label, e.g. ``"CAPEX"``.

    Returns:
        List[Tuple[int, int]]: A list of ``(quarter, amount_million)`` tuples
        sorted by quarter ascending.  If no data exist, an empty list is
        returned.
    """

    return get_quarterly_expenses(year, category_name)


@_make_tool
def get_annual_expense_tool(year: int, category_name: str) -> int:  # noqa: ANN001
    """Return the annual expense (sum of four quarters) for a category.

    Args:
        year: Fiscal year, e.g. ``2015``.
        category_name: Expense category name, e.g. ``"CAPEX"``.

    Returns:
        int: Total amount expressed in *millions* of USD.
    """

    return get_annual_expense(year, category_name)


@_make_tool
def compute_simple_average_tool(numbers: List[int]) -> int:  # noqa: ANN001
    """Compute the integer-floor average of a list of integers.

    Args:
        numbers: Sequence of integer values (e.g. annual CAPEX figures).

    Returns:
        int: ⌊(sum(numbers) / len(numbers))⌋.
    """

    return compute_simple_average(numbers)

###############################################################################
# Supplementary / distraction tools – *not* needed for optimal plan
###############################################################################


@_make_tool
def get_total_expenses_for_year_tool(year: int) -> int:  # noqa: ANN001
    """Return the sum of *all* categories for the supplied year.

    Args:
        year: Four-digit fiscal year.

    Returns:
        int: Aggregate expenses (millions) across every category.
    """

    return get_total_expenses_for_year(year)


@_make_tool
def get_random_financial_fact_tool() -> str:
    """Return an arbitrary, fun – but irrelevant – financial fact.

    Returns:
        str: A random trivia string unrelated to the main task.
    """

    return get_random_financial_fact()

###############################################################################
# Public export consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_expense_categories_tool,
    get_category_id_tool,
    list_years_with_quarterly_data_tool,
    get_quarterly_expenses_tool,
    get_annual_expense_tool,
    compute_simple_average_tool,
    # Decoys
    get_total_expenses_for_year_tool,
    get_random_financial_fact_tool,
]
