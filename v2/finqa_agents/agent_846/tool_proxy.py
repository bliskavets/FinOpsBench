from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes *smolagents*-compatible tool objects that serve as a thin
wrapper around the helper functions defined in ``tools_augmented.py``.

The list of exported tools (``TOOLS``) is consumed by ``agent_runner.py`` when
constructing a ``ToolCallingAgent``.  Each wrapper fulfils the documentation
requirements imposed by the ``@tool`` decorator so that JSON schema generation
succeeds at runtime.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_assumption_categories,
    list_assumption_changes_for_category,
    list_fiscal_years_for_change,
    get_latest_fiscal_year,
    get_impact_for_change_and_year,
    compare_impacts,
    get_average_impact_for_category,  # optional / distractor
)

###############################################################################
# 1. Discovery helpers
###############################################################################

@_make_tool
def list_assumption_categories_tool() -> List[str]:
    """Return every assumption *category* available in the database.

    Args:
    Returns:
        A list of category names sorted alphabetically.
    """

    return list_assumption_categories()


@_make_tool
def list_assumption_changes_for_category_tool(category_name: str) -> List[str]:
    """List every assumption-change description that belongs to *category_name*.

    Args:
        category_name: Exact name of the assumption category (case sensitive),
            e.g. "Discount rate".

    Returns:
        A list of textual assumption-change descriptors that fall under the
        specified category.
    """

    return list_assumption_changes_for_category(category_name)


@_make_tool
def list_fiscal_years_for_change_tool(change_description: str) -> List[int]:
    """Return the fiscal years for which *change_description* has data.

    Args:
        change_description: Exact text that identifies an assumption change,
            e.g. ".5% decrease in discount rate".

    Returns:
        A list of fiscal years (integers) for which an impact figure exists.
    """

    return list_fiscal_years_for_change(change_description)

###############################################################################
# 2. Numeric lookup helpers
###############################################################################

@_make_tool
def get_latest_fiscal_year_tool() -> int:
    """Return the most recent fiscal year present in the dataset.

    Args:
    Returns:
        The maximum fiscal year as an integer (e.g. 2015).
    """

    return get_latest_fiscal_year()


@_make_tool
def get_impact_for_change_and_year_tool(change_description: str, fiscal_year: int) -> float:
    """Retrieve the impact on pension expense for one assumption change.

    Args:
        change_description: Exact textual description of the assumption change
            whose impact you want (e.g. ".5% decrease in discount rate").
        fiscal_year: Fiscal year of interest (e.g. 2015).

    Returns:
        Impact on pension expense expressed in *millions* of USD (positive
        numbers indicate an *increase* in expense).
    """

    return get_impact_for_change_and_year(change_description, fiscal_year)

###############################################################################
# 3. Simple arithmetic / comparison helpers
###############################################################################

@_make_tool
def compare_impacts_tool(value_a: float, value_b: float) -> str:
    """Compare two numeric impacts.

    Args:
        value_a: First impact value.
        value_b: Second impact value.

    Returns:
        "greater" if *value_a* > *value_b*;
        "less"    if *value_a* < *value_b*;
        "equal"   otherwise.
    """

    return compare_impacts(value_a, value_b)

###############################################################################
# 4. Optional / distractor tool – not needed for optimal answer
###############################################################################

@_make_tool
def get_average_impact_for_category_tool(category_name: str, fiscal_year: int) -> float:
    """Return the *average* impact for all changes within a category.

    This helper is **not required** for the shortest reasoning path but is
    provided to enlarge the tool space and make the challenge more realistic.

    Args:
        category_name: Exact name of the category (e.g. "Compensation rate").
        fiscal_year:   Fiscal year for which the average should be computed.

    Returns:
        Average impact (in millions of USD) for the specified category and
        fiscal year.
    """

    return get_average_impact_for_category(category_name, fiscal_year)

###############################################################################
# Exported collection
###############################################################################

TOOLS = [
    list_assumption_categories_tool,
    list_assumption_changes_for_category_tool,
    list_fiscal_years_for_change_tool,
    get_latest_fiscal_year_tool,
    get_impact_for_change_and_year_tool,
    compare_impacts_tool,
    get_average_impact_for_category_tool,  # distractor
]
