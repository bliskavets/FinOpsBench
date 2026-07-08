from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin adapter that exposes every helper in *tools_augmented.py* to the
*smolagents* runtime used by ``agent_runner.py``.  Each helper is wrapped with
smolagents' ``@tool`` decorator so it can be invoked through function-calling
messages coming from the LLM.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_snapshot_dates,
    list_component_types_for_snapshot,
    get_component_amount,
    sum_components,
    simple_math_percentage,
    get_macro_trend,
)

###############################################################################
# Primary tools (required for the correct solution)                           #
###############################################################################


@_make_tool
def list_snapshot_dates_tool() -> List[str]:
    """Return every snapshot date held in the synthetic database."""

    return list_snapshot_dates()


@_make_tool
def list_component_types_for_snapshot_tool(snapshot_date: str) -> List[str]:
    """List portfolio component types recorded on a specific date.

    Args:
        snapshot_date: The snapshot date in "YYYY-MM-DD" format.
    Returns:
        A list of component type strings, e.g. ["FixedRate", "HELOC"].
    """

    return list_component_types_for_snapshot(snapshot_date)


@_make_tool
def get_component_amount_tool(snapshot_date: str, component_type: str) -> float:
    """Fetch the amount (in billions USD) of a single component on a date.

    Args:
        snapshot_date: Snapshot date (YYYY-MM-DD).
        component_type: Component label, e.g. "HELOC".
    Returns:
        Numeric amount in **billions of USD**.
    """

    value = get_component_amount(snapshot_date, component_type)
    if value is None:
        raise ValueError("Component not found for the given snapshot date.")
    return value


@_make_tool
def sum_components_tool(snapshot_date: str, component_types: List[str]) -> float:  # type: ignore[list-item]
    """Sum several component amounts for the chosen snapshot.

    Args:
        snapshot_date: The snapshot date (YYYY-MM-DD).
        component_types: List of component type strings to be summed.
    Returns:
        Sum of the requested components **in billions of USD**.
    """

    total = sum_components(snapshot_date, component_types)
    if total is None:
        raise ValueError("Snapshot date not present in database.")
    return total


@_make_tool
def simple_math_percentage_tool(part: float, whole: float) -> float:
    """Compute 100 × *part* ÷ *whole*.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio.
    Returns:
        Percentage as a float.
    """

    return simple_math_percentage(part, whole)

###############################################################################
# Supplementary / distraction tool                                            #
###############################################################################


@_make_tool
def get_macro_trend_tool(trend_date: str) -> Dict[str, float]:
    """Return macro-economic trend values for the supplied date.

    Args:
        trend_date: Date string in YYYY-MM-DD format.
    Returns:
        A mapping with keys ``fed_funds_rate`` and ``national_hpi``.
    """

    data = get_macro_trend(trend_date)
    if data is None:
        raise ValueError("No macro-trend data for the supplied date.")
    return data

###############################################################################
# List of tools to be consumed by *agent_runner.py*                            #
###############################################################################

TOOLS = [
    list_snapshot_dates_tool,
    list_component_types_for_snapshot_tool,
    get_component_amount_tool,
    sum_components_tool,
    simple_math_percentage_tool,
    get_macro_trend_tool,
]
