from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
A *thin wrapper* that exposes the helper functions contained in
``tools_augmented.py`` as smol-agents compatible **tools**.  Each public
function below is decorated with ``@_make_tool`` so that *smolagents* can turn
it into a JSON-schema aware ``Tool`` object.  The list ``TOOLS`` is what
``agent_runner.py`` imports and passes to the ``ToolCallingAgent``.
"""

from typing import List, Dict, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_security_types,
    list_years_with_impact_data,
    fetch_dilutive_effect,
    get_effects_for_security_over_range,
    total_effect_for_year,
    list_yearly_total_effects,
    compute_average,
    truncate_to_two_decimals,
    get_weighted_average_shares,
    list_weighted_averages_over_range,
)

###############################################################################
# Core analytical tools
###############################################################################


@_make_tool
def list_all_security_types_tool() -> List[str]:
    """Return the security types that may create share dilution."""

    return list_all_security_types()


@_make_tool
def list_years_with_impact_data_tool() -> List[int]:
    """Return the fiscal years for which any dilutive-impact data exist."""

    return list_years_with_impact_data()


@_make_tool
def fetch_dilutive_effect_tool(year: int, security_type: str) -> float:
    """Get the dilutive effect for *one* security type in *one* year.

    Args:
        year: Fiscal year (e.g. ``2013``).
        security_type: Security identifier such as ``"RSU"`` or ``"Options"``.

    Returns:
        Dilutive effect in **millions of shares**.
    """

    return fetch_dilutive_effect(year, security_type)


@_make_tool
def get_effects_for_security_over_range_tool(
    security_type: str, start_year: int, end_year: int
) -> List[float]:
    """Return dilutive effects for a security type across an inclusive range.

    Args:
        security_type: Security identifier (e.g. ``"RSU"``).
        start_year: First fiscal year in the range.
        end_year: Last fiscal year in the range.

    Returns:
        List of dilutive effects ordered chronologically.
    """

    return get_effects_for_security_over_range(security_type, start_year, end_year)


@_make_tool
def total_effect_for_year_tool(year: int) -> float:
    """Return the *total* dilutive effect for the specified fiscal year.

    Args:
        year: Fiscal year of interest.

    Returns:
        Sum of the dilutive effects of all security types, in millions of shares.
    """

    return total_effect_for_year(year)


@_make_tool
def list_yearly_total_effects_tool(start_year: int, end_year: int) -> List[float]:
    """Return yearly *total* dilutive effects across a fiscal-year range.

    Args:
        start_year: First fiscal year in the inclusive range.
        end_year: Last fiscal year in the inclusive range.

    Returns:
        List of yearly totals ordered from ``start_year`` through ``end_year``.
    """

    return list_yearly_total_effects(start_year, end_year)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of the supplied numbers.

    Args:
        values: List of numeric values.

    Returns:
        Simple arithmetic mean.
    """

    return compute_average(values)


@_make_tool
def truncate_to_two_decimals_tool(value: float) -> float:
    """Truncate (not round) a float to two decimal places.

    Args:
        value: Numeric value to truncate.

    Returns:
        Value after truncation, e.g. ``0.966 → 0.96``.
    """

    return truncate_to_two_decimals(value)

###############################################################################
# Distraction / supplementary tools
###############################################################################


@_make_tool
def get_weighted_average_shares_tool(year: int) -> Tuple[float, float]:
    """Return (basic, diluted) weighted-average share counts for a year.

    Args:
        year: Fiscal year.

    Returns:
        Two-tuple ``(basic, diluted)`` – each value in millions of shares.
    """

    return get_weighted_average_shares(year)


@_make_tool
def list_weighted_averages_over_range_tool(
    start_year: int, end_year: int
) -> Dict[int, Tuple[float, float]]:
    """Return weighted-average share counts for an inclusive year range.

    Args:
        start_year: First fiscal year (inclusive).
        end_year: Last fiscal year (inclusive).

    Returns:
        Mapping: year → ``(basic, diluted)`` weighted-average share counts.
    """

    return list_weighted_averages_over_range(start_year, end_year)

###############################################################################
# Public export consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_all_security_types_tool,
    list_years_with_impact_data_tool,
    fetch_dilutive_effect_tool,
    get_effects_for_security_over_range_tool,
    total_effect_for_year_tool,
    list_yearly_total_effects_tool,
    compute_average_tool,
    truncate_to_two_decimals_tool,
    # --- distractors ------------------------------------------------------
    get_weighted_average_shares_tool,
    list_weighted_averages_over_range_tool,
]
