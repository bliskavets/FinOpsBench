from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
A thin *adapter* layer that exposes the domain-specific helpers implemented in
``tools_augmented.py`` as *smolagents*-compatible tools.  The only purpose of
this file is to build the ``TOOLS`` list that ``agent_runner.py`` expects.

**NOTE**: No business-logic lives here – we simply forward all calls to the
real functions.  This keeps the public contract identical to what the agent
sees in ``agent.py`` yet lets users plug in their *own* reasoning while still
re-using the same stable tool definitions.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import *real* functions that talk to the synthetic finance SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metric_names,
    get_metric_id_by_name,
    get_period_id,
    get_cash_flow_value,
    calculate_percentage,
)

###############################################################################
# 🛠️  Wrapper helpers – identical signature + descriptive docstrings
###############################################################################


@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return an alphabetically–sorted list of *all* metric names present.

    Returns:
        List[str]: Metric names such as ``["adjusted_consolidated", "non_tower", ...]``.
    """

    return list_all_metric_names()


@_make_tool
def get_metric_id_by_name_tool(metric_name: str) -> int:
    """Translate *metric_name* into its internal numeric identifier.

    Args:
        metric_name (str): Human-readable metric name (e.g. ``"non_tower"``).

    Returns:
        int: Primary-key value from the ``metrics`` table.
    """

    return get_metric_id_by_name(metric_name)


@_make_tool
def get_period_id_tool(months: int, period_end: str) -> int:
    """Return the identifier for a reporting period.

    Args:
        months (int): Duration of the period in months (3, 6, 9, 12 …).
        period_end (str): Period end date in ISO format (``YYYY-MM-DD``).

    Returns:
        int: Primary-key value from the ``periods`` table.
    """

    return get_period_id(months, period_end)


@_make_tool
def get_cash_flow_value_tool(metric_id: int, period_id: int) -> int:
    """Fetch the cash-flow figure (in *thousands* of USD).

    Args:
        metric_id (int): Obtained via :pyfunc:`get_metric_id_by_name_tool`.
        period_id (int): Obtained via :pyfunc:`get_period_id_tool`.

    Returns:
        int: Signed cash-flow amount.
    """

    return get_cash_flow_value(metric_id, period_id)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimal_places: int = 1) -> str:
    """Express *part* as a percentage of *whole*.

    Args:
        part (float): Numerator.
        whole (float): Denominator.
        decimal_places (int, optional): Number of digits after the decimal point; defaults to **1**.

    Returns:
        str: Formatted percentage string (e.g. ``"-3.7%"``).
    """

    return calculate_percentage(part, whole, decimal_places)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_metric_names_tool,
    get_metric_id_by_name_tool,
    get_period_id_tool,
    get_cash_flow_value_tool,
    calculate_percentage_tool,
]
