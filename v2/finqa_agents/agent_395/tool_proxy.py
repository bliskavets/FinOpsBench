from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions implemented in *tools_augmented.py*
as *smolagents* tools so that `agent_runner.py` (and therefore any user of the
folder) can simply do

    from tool_proxy import TOOLS

and obtain the list of ready-to-call Tool objects.

The only change compared with the first attempt is that every docstring now
contains an explicit **Args / Returns** section naming *all* parameters, which
is mandatory for `smolagents.tools.tool` to successfully build the JSON
schema that underlies the function-calling interface.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    resolve_year_to_id,
    list_available_years,
    list_revenue_types,
    fetch_revenue_amount,
    calculate_percentage,
    fetch_segment_revenue,  # distraction tool – not required for the core task
)

###############################################################################
# Tool wrappers – each helper is wrapped with @_make_tool
###############################################################################


@_make_tool
def resolve_year_to_id_tool(year: int) -> int:  # noqa: D401
    """Return the *internal* database identifier for a fiscal year.

    Args:
        year: Fiscal year expressed as a four-digit integer (e.g. ``2014``).

    Returns:
        The surrogate key (primary-key ``id``) used inside the SQLite database
        for that fiscal year.
    """

    return resolve_year_to_id(year)


@_make_tool
def list_available_years_tool() -> List[int]:  # noqa: D401
    """List every fiscal year stored in the synthetic finance database.

    Args:
    Returns:
        A list of fiscal years **sorted in ascending order**, e.g.
        ``[2012, 2013, 2014, 2015, 2016]``.
    """

    return list_available_years()


@_make_tool
def list_revenue_types_tool() -> List[str]:  # noqa: D401
    """Return all revenue category names present in the dataset.

    Args:
    Returns:
        A list of strings such as ``["total_sales", "intersegment_sales", …]``.
    """

    return list_revenue_types()


@_make_tool
def fetch_revenue_amount_tool(year_id: int, revenue_type_name: str) -> float:  # noqa: D401
    """Fetch the numeric amount for a revenue *type* in a given fiscal year.

    Args:
        year_id: Internal year identifier obtained via
            :pyfunc:`resolve_year_to_id_tool` (e.g. ``2``).
        revenue_type_name: Exact revenue category name (e.g.
            ``"intersegment_sales"``).

    Returns:
        The revenue amount as a floating-point number.
    """

    return fetch_revenue_amount(year_id, revenue_type_name)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 2) -> str:  # noqa: D401
    """Convert *numerator / denominator* into a percentage string.

    Args:
        numerator: The partial value (e.g. intersegment sales).
        denominator: The total value (e.g. total sales).
        decimals: Number of decimal places to include in the formatted string.
            Defaults to ``2``.

    Returns:
        Percentage formatted with the requested precision, suffixed with the
        percent sign – e.g. ``"2.45%"``.
    """

    return calculate_percentage(numerator, denominator, decimals)


@_make_tool
def fetch_segment_revenue_tool(segment_name: str, year: int) -> float:  # noqa: D401
    """Retrieve revenue for an *operating segment* in a specific fiscal year.

    This helper is **not** required for the main question; it merely adds
    realism and potential distraction for the agent.

    Args:
        segment_name: Name of the operating segment, e.g. ``"Energy"``.
        year: Fiscal year as a four-digit integer, e.g. ``2014``.

    Returns:
        Segment revenue expressed as a floating-point number.
    """

    return fetch_segment_revenue(segment_name, year)

###############################################################################
# Public export expected by agent_runner.py
###############################################################################

TOOLS = [
    resolve_year_to_id_tool,
    list_available_years_tool,
    list_revenue_types_tool,
    fetch_revenue_amount_tool,
    calculate_percentage_tool,
    fetch_segment_revenue_tool,
]
