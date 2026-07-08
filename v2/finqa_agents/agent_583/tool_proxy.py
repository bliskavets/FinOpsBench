from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the available domain-specific helper functions to *smolagents*
via the `@tool` decorator.  The list `TOOLS` is imported by
`agent_runner.py` to build a `ToolCallingAgent`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level business logic lives in tools_augmented.py – import it here
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_businesses as _list_businesses,
    get_metric_millions as _get_metric_millions,
    million_to_dollar as _million_to_dollar,
    get_active_revenue_total as _get_active_revenue_total,  # distractor
)

# ---------------------------------------------------------------------------
# Public wrappers exposed to the language model
# ---------------------------------------------------------------------------

@_make_tool
def list_businesses_tool(status: str = "all") -> List[str]:
    """Return business names filtered by *status*.

    Args:
        status: "active", "discontinued" or "all" (default).
    Returns:
        A list of matching business names.
    """
    return _list_businesses(status=status)


@_make_tool
def get_metric_millions_tool(business_name: str, year: int, metric: str = "pretax_loss") -> float:
    """Fetch a financial *metric* (in millions USD) for a given business/year.

    Args:
        business_name: Exact business name (case-sensitive).
        year: Fiscal year (e.g. 2001).
        metric: "pretax_loss" (default) or "revenue".
    Returns:
        Numeric value in millions of US dollars.
    """
    return _get_metric_millions(business_name, year, metric)  # type: ignore[arg-type]


@_make_tool
def million_to_dollar_tool(amount_in_millions: float) -> int:
    """Convert an amount expressed in *millions* of dollars to **dollars**.

    Args:
        amount_in_millions: Amount in millions.
    Returns:
        Equivalent amount in integer dollars.
    """
    return _million_to_dollar(amount_in_millions)


# ------------------------------ Distractor ------------------------------
@_make_tool
def get_active_revenue_total_tool(year: int) -> float:
    """Aggregate revenue (in millions) for all *active* businesses.

    This helper is **not** required for the target task but is provided to give
    the agent additional, potentially distracting, capabilities.

    Args:
        year: Fiscal year.
    Returns:
        Total active-business revenue for the given year, in millions.
    """
    return _get_active_revenue_total(year)


# ---------------------------------------------------------------------------
# List of tool callables consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_businesses_tool,
    get_metric_millions_tool,
    million_to_dollar_tool,
    get_active_revenue_total_tool,  # noise – but intentionally exposed
]
