from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This file adapts the low-level helper functions defined in *tools_augmented.py*
so that they can be consumed by HuggingFace’s *smolagents* framework.  Each
helper is wrapped with the `@_make_tool` decorator, which turns the plain
Python callables into `smolagents.Tool` objects that expose an auto-generated
JSON-schema describing their arguments and return types.

The resulting `TOOLS` list is imported by *agent_runner.py* and therefore must
contain **only** objects produced by `@_make_tool`.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_preferred_stock_series,
    list_redemption_events_for_security,
    get_event_metric_value,
    multiply_numbers,
)

###############################################################################
# Wrapped tool functions
###############################################################################


@_make_tool
def list_preferred_stock_series_tool() -> List[str]:  # noqa: D401 – imperative style
    """Return the names of every preferred-stock series issued by the company.

    Returns:
        List[str]: An alphabetically sorted list where each element is the exact
            security name (for example, ``"Series M Preferred Stock"``).
    """

    return list_preferred_stock_series()


@_make_tool
def list_redemption_events_for_security_tool(security_name: str) -> List[Tuple[str, str]]:  # type: ignore[override]
    """List all redemption events recorded for a given security.

    Args:
        security_name: Exact name of the security (e.g. ``"Series M Preferred Stock"``).

    Returns:
        List[Tuple[str, str]]: A list of ``(action_date, description)`` pairs
        sorted by date ascending. ``action_date`` is an ISO-8601 string
        (``YYYY-MM-DD``).
    """

    return list_redemption_events_for_security(security_name)


@_make_tool
def get_event_metric_value_tool(
    security_name: str, action_date: str, metric_name: str
) -> Optional[int]:  # type: ignore[override]
    """Retrieve an integer metric (e.g. *shares*, *price_per_share*) for one event.

    Args:
        security_name: Exact security name.
        action_date: ISO date string identifying the redemption event.
        metric_name: Name of the metric column to fetch.

    Returns:
        Optional[int]: The metric value if it exists, else ``None``.
    """

    return get_event_metric_value(security_name, action_date, metric_name)


@_make_tool
def multiply_numbers_tool(a: int, b: int) -> int:  # type: ignore[override]
    """Return the product of two integers.

    Args:
        a: First factor.
        b: Second factor.
    Returns:
        int: ``a * b``
    """

    return multiply_numbers(a, b)

###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_preferred_stock_series_tool,
    list_redemption_events_for_security_tool,
    get_event_metric_value_tool,
    multiply_numbers_tool,
]
