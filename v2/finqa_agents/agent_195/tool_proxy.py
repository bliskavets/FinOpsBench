from __future__ import annotations

"""Tool-proxy module that exposes the functions implemented in
`tools_augmented.py` to a smolagents `ToolCallingAgent`.

Each wrapper below is decorated with `@_make_tool` so the agent can invoke the
underlying business-logic helpers at run-time.  The *signatures* and *docstrings*
are kept in sync with the wrapped functions so that smolagents can auto-generate
correct JSON-schemas for tool calling.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_reporting_periods,
    get_total_combined_nol_billion,
    list_breakdown_labels,
    get_breakdown_amount_by_label,
    calculate_percentage,
    # extras / distraction helpers
    get_nol_category_amounts_for_period,
    get_recent_period_with_highest_combined_nol,
)

###############################################################################
# Core tools that are genuinely needed for solving the task
###############################################################################


@_make_tool
def list_reporting_periods_tool() -> List[str]:
    """Return all reporting dates stored in the synthetic finance database.

    Returns:
        A list of ISO-formatted date strings (YYYY-MM-DD) in ascending order.
    """

    return list_reporting_periods()


@_make_tool
def get_total_combined_nol_billion_tool(as_of_date: str) -> float:
    """Return the *combined* (federal + state) net operating loss amount.

    Args:
        as_of_date: Reporting-period end-date in ISO format (YYYY-MM-DD).

    Returns:
        Amount in **billions** of USD for the combined NOL category.
    """

    return get_total_combined_nol_billion(as_of_date)


@_make_tool
def list_breakdown_labels_tool(as_of_date: str) -> List[str]:
    """List every available description label in the detailed breakdown table.

    Args:
        as_of_date: Reporting-period end-date (YYYY-MM-DD).

    Returns:
        A list of description labels that exist for that period.
    """

    return list_breakdown_labels(as_of_date)


@_make_tool
def get_breakdown_amount_by_label_tool(as_of_date: str, description_label: str) -> float:
    """Return the amount tied to a specific breakdown label.

    Args:
        as_of_date: Reporting-period end-date (YYYY-MM-DD).
        description_label: Exact description string to look up (e.g. ``stock_option_losses``).

    Returns:
        Amount (in **billions** of USD) associated with *description_label* for that date.
    """

    return get_breakdown_amount_by_label(as_of_date, description_label)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> float:
    """Calculate *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).

    Returns:
        Percentage rounded to the nearest whole integer.
    """

    return calculate_percentage(part, whole)

###############################################################################
# Supplementary / distraction tools – not required for the optimal plan
###############################################################################


@_make_tool
def get_nol_category_amounts_for_period_tool(as_of_date: str) -> Dict[str, float]:
    """Return a mapping from NOL category name to its amount for the given date.

    Args:
        as_of_date: Reporting period end-date (YYYY-MM-DD).

    Returns:
        Dictionary ``{category_name: amount_billion}``.
    """

    return get_nol_category_amounts_for_period(as_of_date)


@_make_tool
def get_recent_period_with_highest_combined_nol_tool() -> str:
    """Return the reporting date with the highest combined NOL figure currently stored.

    Returns:
        ISO-formatted date string (YYYY-MM-DD).
    """

    return get_recent_period_with_highest_combined_nol()

###############################################################################
# Aggregate list imported by `agent_runner.py`
###############################################################################

TOOLS = [
    list_reporting_periods_tool,
    get_total_combined_nol_billion_tool,
    list_breakdown_labels_tool,
    get_breakdown_amount_by_label_tool,
    calculate_percentage_tool,
    # extras
    get_nol_category_amounts_for_period_tool,
    get_recent_period_with_highest_combined_nol_tool,
]