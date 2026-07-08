from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in ``tools_augmented.py`` as
*smolagents*-compatible callable **tools**.

Each helper is wrapped in a ``@tool``-decorated function whose docstring is
written in Google-style so that *smolagents* can derive a valid JSON schema
for function-calling.  The exported list ``TOOLS`` is imported by
``agent_runner.py``.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_segments,
    get_segment_id,
    list_financial_metrics_for_segment_year,
    get_financial_value,
    list_customer_groups,
    get_customer_group_id,
    get_customer_sales_percentage,
    get_operating_earnings,   # distraction
    list_metrics_available,   # distraction
)

###############################################################################
# Primary (use-case) tools
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return every business-segment name stored inside the synthetic DB.

    Returns:
        A list of segment names, e.g. ``["Home and Networks Mobility", ...]``.
    """

    return list_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Translate *segment_name* into its internal numeric ``segment_id``.

    Args:
        segment_name: Exact business-segment name as returned by
            :pyfunc:`list_segments_tool`.

    Returns:
        The integer identifier that uniquely represents the segment.
    """

    return get_segment_id(segment_name)


@_make_tool
def list_financial_metrics_for_segment_year_tool(segment_id: int, year: int) -> List[str]:
    """List all financial metric labels for the specified *(segment, year)*.

    Args:
        segment_id: Numeric identifier of the segment.
        year: Four-digit fiscal year, e.g. ``2008``.

    Returns:
        A list of metric labels such as ``["net_sales_million", "operating_earnings_million"]``.
    """

    return list_financial_metrics_for_segment_year(segment_id, year)


@_make_tool
def get_financial_value_tool(segment_id: int, year: int, metric: str) -> float:
    """Fetch the *value* for a specific financial metric.

    Args:
        segment_id: Numeric segment identifier.
        year: Fiscal year under consideration.
        metric: Metric label to retrieve (e.g. ``"net_sales_million"``).

    Returns:
        The metric value expressed in **millions of U.S. dollars**.
    """

    return get_financial_value(segment_id, year, metric)


@_make_tool
def list_customer_groups_tool() -> List[str]:
    """Return the textual descriptions of all predefined customer groups.

    Returns:
        A list such as ``["Top5", "Top10", "InternationalCustomers"]``.
    """

    return list_customer_groups()


@_make_tool
def get_customer_group_id_tool(group_description: str) -> int:
    """Translate *group_description* to its internal numeric ``group_id``.

    Args:
        group_description: Human-readable customer-group label (e.g. ``"Top5"``).

    Returns:
        The integer identifier for the customer group.
    """

    return get_customer_group_id(group_description)


@_make_tool
def get_customer_sales_percentage_tool(segment_id: int, year: int, group_description: str) -> float:
    """Return the percent of sales attributable to a customer group.

    Args:
        segment_id: Numeric segment identifier.
        year: Fiscal year.
        group_description: Label of the customer group, e.g. ``"Top5"``.

    Returns:
        Percentage value such as ``41.0`` meaning 41 % of sales.
    """

    return get_customer_sales_percentage(segment_id, year, group_description)

###############################################################################
# Supplementary / distraction tools
###############################################################################


@_make_tool
def get_operating_earnings_tool(segment_name: str, year: int) -> float:
    """Fetch the operating earnings for a given segment and fiscal year.

    This tool is **not required** to compute the correct answer; it exists to
    provide additional surface area for the agent.

    Args:
        segment_name: Exact business-segment name.
        year: Four-digit fiscal year (e.g. ``2009``).

    Returns:
        Operating earnings expressed in millions of U.S. dollars.
    """

    return get_operating_earnings(segment_name, year)


@_make_tool
def list_metrics_available_tool() -> Dict[str, List[int]]:
    """Return a mapping from *metric name* to the years for which data exists.

    Returns:
        A dictionary whose keys are metric labels and whose values are lists of
        years (e.g. ``{"net_sales_million": [2007, 2008, 2009], ...}``).
    """

    return list_metrics_available()


###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_segments_tool,
    get_segment_id_tool,
    list_financial_metrics_for_segment_year_tool,
    get_financial_value_tool,
    list_customer_groups_tool,
    get_customer_group_id_tool,
    get_customer_sales_percentage_tool,
    # Distraction tools
    get_operating_earnings_tool,
    list_metrics_available_tool,
]
