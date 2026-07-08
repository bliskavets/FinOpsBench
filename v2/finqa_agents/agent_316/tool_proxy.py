from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions implemented in *tools_augmented.py* as
*smolagents*-compatible tools.  Each wrapper does nothing more than delegate
its call to the underlying implementation while providing a **complete**
doc-string so that *smolagents* can successfully create an OpenAI-style JSON
schema for the function.

The only public symbol that `agent_runner.py` relies on is the list **TOOLS**
containing all wrapped functions.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the real business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories_by_classification as _list_categories_by_classification,
    get_yearly_compensation as _get_yearly_compensation,
    list_available_years as _list_available_years,
    get_category_classification as _get_category_classification,
    get_employee_compensation as _get_employee_compensation,
    list_all_categories as _list_all_categories,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def list_categories_by_classification_tool(classification: str) -> List[str]:
    """Return every compensation category that has the supplied classification.

    Args:
        classification: The classification label (e.g. "stock_based", "cash").

    Returns:
        A **sorted** list of category names that belong to the given
        classification.
    """

    return _list_categories_by_classification(classification)


@_make_tool
def get_yearly_compensation_tool(year: int, category: str) -> float:
    """Return the aggregated dollar amount for the specified (year, category).

    Args:
        year: 4-digit fiscal year (e.g. 2018).
        category: Compensation category name (e.g. "stock_options").

    Returns:
        The dollar amount recorded in the *yearly_compensation* table for the
        requested pair.
    """

    return _get_yearly_compensation(year, category)


@_make_tool
def list_available_years_tool() -> List[int]:
    """List every fiscal year for which the database contains any data.

    Args:
        None

    Returns:
        A sorted list of 4-digit years present in the *years* table.
    """

    return _list_available_years()


@_make_tool
def get_category_classification_tool(category: str) -> str:
    """Return the classification associated with a compensation category.

    Args:
        category: Compensation category name (e.g. "espp").

    Returns:
        The classification label for the supplied category (e.g. "stock_based").
    """

    return _get_category_classification(category)


@_make_tool
def get_employee_compensation_tool(emp_id: int, year: int, category: str) -> float:
    """Return the amount of a category granted to a single employee in a year.

    Args:
        emp_id: Employee identifier.
        year: Fiscal year of interest.
        category: Compensation category name.

    Returns:
        Dollar amount recorded in *employee_compensation* for the supplied
        keys.  If no record exists, **0.0** is returned.
    """

    return _get_employee_compensation(emp_id, year, category)


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return all compensation category names in the database.

    Args:
        None

    Returns:
        An alphabetically sorted list containing every category name.
    """

    return _list_all_categories()


# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------
TOOLS = [
    list_categories_by_classification_tool,
    get_yearly_compensation_tool,
    list_available_years_tool,
    get_category_classification_tool,
    get_employee_compensation_tool,
    list_all_categories_tool,
]
