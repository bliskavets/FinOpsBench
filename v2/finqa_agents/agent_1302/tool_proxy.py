from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
A thin *adapter* layer that exposes the low-level utility functions found in
`tools_augmented.py` as *smolagents-compatible* tools.  The main driver script
(`agent_runner.py`) merely needs a list called ``TOOLS`` containing the wrapped
functions – this file fulfils that contract.

Each wrapper is decorated with ``@_make_tool`` so that *smolagents* can auto-
generate the JSON schemas required for tool calling.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_cost_categories,
    get_category_cost_for_year,
    compute_percentage_change,
    compute_difference,
    list_acquisitions_after,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
###############################################################################

@_make_tool
def list_available_cost_categories_tool() -> List[str]:
    """Return the names of all cost-category buckets stored in the finance DB.

    Returns:
        A list with one string per cost category (sorted alphabetically).
    """
    return list_available_cost_categories()


@_make_tool
def get_category_cost_for_year_tool(category_name: str, fiscal_year: int) -> float:  # noqa: D401,E501
    """Return the *nominal* cost amount for the requested category and year.

    Args:
        category_name: The exact name of the cost category (e.g., "data center cost").
        fiscal_year:   Four-digit fiscal year (e.g., 2013).

    Returns:
        The cost value as a floating-point number.

    Raises:
        ValueError: If the requested (category, year) combination is missing.
    """
    value = get_category_cost_for_year(category_name, fiscal_year)
    if value is None:
        raise ValueError(
            f"No cost data available for category '{category_name}' in year {fiscal_year}."
        )
    return value


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:  # noqa: D401,E501
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The more recent numeric value.
        old_value: The prior numeric value.

    Returns:
        Percentage change expressed in *percentage points* (e.g., ``10.0`` means 10 %).
    """
    return compute_percentage_change(new_value, old_value)


@_make_tool
def compute_difference_tool(value_a: float, value_b: float) -> float:  # noqa: D401,E501
    """Subtract *value_b* from *value_a* and return the arithmetic difference.

    Args:
        value_a: Minuend.
        value_b: Subtrahend.

    Returns:
        value_a − value_b
    """
    return compute_difference(value_a, value_b)


# The following tool is a *distractor* – it is not essential for the optimal
# reasoning path but is included to replicate the full environment.
@_make_tool
def list_acquisitions_after_tool(year: int) -> List[Dict[str, Any]]:  # noqa: D401,E501
    """Return company acquisitions that closed *after* the specified year.

    Args:
        year: Only acquisitions strictly later than this year are returned.

    Returns:
        A list of dictionaries with keys ``target_name``, ``acquisition_year`` and
        ``cost_million``.
    """
    rows = list_acquisitions_after(year)
    return [
        {"target_name": r[0], "acquisition_year": r[1], "cost_million": r[2]} for r in rows
    ]

###############################################################################
#                           COLLECT TOOLS FOR EXPORT                          #
###############################################################################

TOOLS = [
    list_available_cost_categories_tool,
    get_category_cost_for_year_tool,
    compute_percentage_change_tool,
    compute_difference_tool,
    list_acquisitions_after_tool,  # deliberately included as noise
]