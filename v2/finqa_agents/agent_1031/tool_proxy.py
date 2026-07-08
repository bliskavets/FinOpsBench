from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers located in *tools_augmented.py* as
*smolagents* compatible tools so that *agent_runner.py* can build a
ToolCallingAgent that is able to invoke them.

Each low-level function is wrapped with the `@tool` decorator from
`smolagents.tools`.  The decorator turns an ordinary python callable into a
Tool object that the LLM can reference by name while reasoning.

The list called `TOOLS` is exactly what *agent_runner.py* imports and passes to
`ToolCallingAgent`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain functions (direct DB access is hidden inside)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_fiscal_year_id,
    get_net_revenue,
    year_over_year_net_revenue_change,
    get_driver_id,
    driver_base_impact,
    driver_adjustments_total,
    list_operating_segments,
    segment_net_revenue,
)

# ---------------------------------------------------------------------------
# Decorated wrappers – MUST include docstrings for every argument so that
# the *smolagents* validator is satisfied.
# ---------------------------------------------------------------------------

@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Return the surrogate key (*fy_id*) for a fiscal year.

    Args:
        year: Calendar year, e.g. ``2004``.

    Returns:
        Integer primary-key identifying that fiscal year inside the database.
    """
    return get_fiscal_year_id(year)


@_make_tool
def get_net_revenue_tool(year: int) -> float:
    """Company-wide net revenue for the specified year.

    Args:
        year: Calendar year, e.g. ``2003``.

    Returns:
        Net revenue expressed in **millions of USD**.
    """
    return get_net_revenue(year)


@_make_tool
def year_over_year_net_revenue_change_tool(year: int) -> float:
    """Change in net revenue versus the preceding year.

    Args:
        year: The *current* year – the function subtracts the prior year
              automatically.

    Returns:
        YoY change in net revenue (millions of dollars).
    """
    return year_over_year_net_revenue_change(year)


@_make_tool
def get_driver_id_tool(driver_name: str) -> int:
    """Return the unique identifier of a change-driver.

    Args:
        driver_name: Driver label, e.g. ``"volume_weather"``.

    Returns:
        Integer ``driver_id`` corresponding to that label.
    """
    return get_driver_id(driver_name)


@_make_tool
def driver_base_impact_tool(year: int, driver_name: str) -> float:
    """Base (pre-adjustment) impact of a driver on YoY change.

    Args:
        year: Calendar year examined, e.g. ``2004``.
        driver_name: Driver label, e.g. ``"base_rates"``.

    Returns:
        Impact amount in millions of dollars.
    """
    return driver_base_impact(year, driver_name)


@_make_tool
def driver_adjustments_total_tool(year: int, driver_name: str) -> float:
    """Aggregate of all recorded adjustments for a driver in a year.

    Args:
        year: Calendar year, e.g. ``2004``.
        driver_name: Driver label, e.g. ``"volume_weather"``.

    Returns:
        Sum of adjustments (millions of USD); ``0.0`` if none exist.
    """
    return driver_adjustments_total(year, driver_name)


# -----------------------------  Optional / decoys  -------------------------

@_make_tool
def list_operating_segments_tool() -> List[str]:
    """List names of the company’s operating segments (decoy)."""
    return list_operating_segments()


@_make_tool
def segment_net_revenue_tool(year: int, segment_name: str) -> float:
    """Net revenue for a specific operating segment and year (decoy).

    Args:
        year: Calendar year.
        segment_name: Name of the operating segment.

    Returns:
        Net revenue for that segment in millions of USD.
    """
    return segment_net_revenue(year, segment_name)


# ---------------------------------------------------------------------------
# Public list of tools consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_fiscal_year_id_tool,
    get_net_revenue_tool,
    year_over_year_net_revenue_change_tool,
    get_driver_id_tool,
    driver_base_impact_tool,
    driver_adjustments_total_tool,
    list_operating_segments_tool,  # decoy
    segment_net_revenue_tool,      # decoy
]
