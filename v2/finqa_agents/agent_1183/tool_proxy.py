from __future__ import annotations

"""tool_proxy.py – exposes to *smolagents* the exact same helpers that are
wrapped inside agent.py.  The agent_runner.py script simply imports the
`TOOLS` list from here and passes it to *smolagents*’ `ToolCallingAgent`.

Every wrapper *must* contain a well-formed docstring whose **Args** / **Returns**
sections mention every parameter, otherwise *smolagents* will refuse to build
its JSON schema.  The earlier version was missing those descriptions, hence the
DocstringParsingException you saw.
"""

from typing import List, Tuple, Union

# ---------------------------------------------------------------------------
# Business-logic helpers (talk to SQLite DB)                                  
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    fetch_metric_id,
    fetch_metric_value,
    calculate_percent_change,
    list_divisions,
    fetch_revenue_component,
    get_metric_trend,
)

# ---------------------------------------------------------------------------
# Decorator from *smolagents* to mark a function as a tool.                   
# Provide a tiny fallback so this file stays import-able even when            
# *smolagents* is absent (e.g. certain CI environments).                     
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover

    def _make_tool(fn):  # type: ignore
        """No-op replacement when *smolagents* is unavailable."""

        return fn

# ---------------------------------------------------------------------------
# Core wrappers – NEEDED for the agent to compute the correct answer          
# ---------------------------------------------------------------------------


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all financial metric names stored in the database.

    Returns:
        List[str]: Alphabetically sorted list of metric names
        (e.g. ``["EBITDA", "net revenue", ...]``).
    """

    return list_available_metrics()


@_make_tool
def fetch_metric_id_tool(metric_name: str) -> int:
    """Translate a metric’s *name* to its internal database identifier.

    Args:
        metric_name (str): Human-readable metric name, case-insensitive
            (for example ``"net revenue"``).

    Returns:
        int: Numeric identifier you can pass to other DB helpers.
    """

    return fetch_metric_id(metric_name)


@_make_tool
def fetch_metric_value_tool(year: int, metric_id: int) -> int:
    """Fetch the value (in millions USD) of a metric for a given fiscal year.

    Args:
        year (int): Fiscal year of interest (e.g. ``2013``).
        metric_id (int): Identifier obtained via :pyfunc:`fetch_metric_id_tool`.

    Returns:
        int: Metric value expressed in millions of US dollars.
    """

    return fetch_metric_value(year, metric_id)


@_make_tool
def calculate_percent_change_tool(
    old_value: Union[int, float],
    new_value: Union[int, float],
) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (int | float): Starting value.
        new_value (int | float): Ending value.

    Returns:
        float: Percent change rounded to **one decimal place**
        (e.g. ``3.8`` for 3.8 %).
    """

    return calculate_percent_change(old_value, new_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction wrappers – NOT required for the answer         
# ---------------------------------------------------------------------------


@_make_tool
def list_divisions_tool() -> List[str]:
    """Return all company divisions recorded in the database.

    Returns:
        List[str]: Divisions such as ``["Utility", "Wholesale", ...]``.
    """

    return list_divisions()


@_make_tool
def fetch_revenue_component_tool(
    year: int,
    division_name: str,
    component_name: str,
) -> Tuple[int, str]:
    """Return the amount (in millions) for a specific revenue component.

    Args:
        year (int): Fiscal year (e.g. ``2014``).
        division_name (str): Division, case-insensitive (e.g. ``"Utility"``).
        component_name (str): Component label such as
            ``"asset retirement obligation"``.

    Returns:
        Tuple[int, str]: ``(amount_in_millions, "millions USD")``.
    """

    return fetch_revenue_component(year, division_name, component_name)


@_make_tool
def get_metric_trend_tool(
    metric_name: str,
    start_year: int,
    end_year: int,
) -> List[Tuple[int, int]]:
    """Return a chronological list of *(year, value)* pairs for a metric.

    Args:
        metric_name (str): Metric name (e.g. ``"net revenue"``).
        start_year (int): First fiscal year in the desired range.
        end_year (int): Last fiscal year in the desired range.

    Returns:
        List[Tuple[int, int]]: Sorted list like ``[(2010, 4321), (2011, 4500), ...]``.
    """

    return get_metric_trend(metric_name, start_year, end_year)

# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py                                     
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_metrics_tool,
    fetch_metric_id_tool,
    fetch_metric_value_tool,
    calculate_percent_change_tool,
    list_divisions_tool,
    fetch_revenue_component_tool,
    get_metric_trend_tool,
]
