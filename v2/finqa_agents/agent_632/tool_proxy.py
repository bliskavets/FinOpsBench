from __future__ import annotations

"""Proxy module that adapts the public call-ables from `tools_augmented.py`
so they can be consumed by HuggingFace's *smolagents* framework.

Each wrapper merely forwards the call to the real implementation while adding a
rich docstring.  All wrappers are collected into the public constant
`TOOLS`, which `agent_runner.py` imports and feeds into the `ToolCallingAgent`.
"""

from typing import List, Optional, Dict  # noqa: F401 – needed for type hints

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_grant_ids_for_year,
    list_valuation_metrics_for_grant,
    get_valuation_for_grant,
    compute_average,
    compute_percentage_decline,
    list_yearly_volatility_metrics,
    get_available_valuation_metrics,
)

###############################################################################
# Thin wrappers around real domain-logic functions
###############################################################################


@_make_tool
def list_grant_ids_for_year_tool(year: int) -> List[int]:
    """Return all stock-option *grant IDs* recorded for a given calendar year.

    Args:
        year: Four-digit fiscal year (e.g. **2011**).

    Returns:
        A list of integer grant IDs sorted in ascending order.
    """
    return list_grant_ids_for_year(year)


@_make_tool
def list_valuation_metrics_for_grant_tool(grant_id: int) -> List[str]:
    """List the valuation metrics available for a single stock-option grant.

    Args:
        grant_id: Primary-key identifier of the grant you want to inspect.

    Returns:
        A list of metric names (strings) such as
        ``["weighted_avg_estimated_fair_value", "intrinsic_value"]``.
    """
    return list_valuation_metrics_for_grant(grant_id)


@_make_tool
def get_valuation_for_grant_tool(grant_id: int, metric: str) -> Optional[float]:
    """Retrieve the numeric *value* of a given valuation *metric* for one grant.

    Args:
        grant_id: Identifier of the stock-option grant record.
        metric:   Name of the valuation metric (e.g. ``"weighted_avg_estimated_fair_value"``).

    Returns:
        The metric's numeric value if present; otherwise **null**.
    """
    return get_valuation_for_grant(grant_id, metric)


@_make_tool
def compute_average_tool(numbers: List[float], decimals: int = 4) -> float:
    """Compute the arithmetic mean of *numbers* rounded to a given precision.

    Args:
        numbers:  Sequence of numeric values to average.
        decimals: Number of decimal places to round the result to (default **4**).

    Returns:
        The rounded average.
    """
    return compute_average(numbers, decimals)


@_make_tool
def compute_percentage_decline_tool(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Calculate the percentage decline between two numeric values.

    Args:
        old_value: Baseline (earlier-period) value.
        new_value: Comparative (later-period) value.
        decimals:  Number of decimal places in the formatted percentage string (default **1**).

    Returns:
        A string such as ``"10.8%"`` representing the decline.
    """
    return compute_percentage_decline(old_value, new_value, decimals)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal plan
# ---------------------------------------------------------------------------


@_make_tool
def list_yearly_volatility_metrics_tool(year: int) -> Dict[str, float]:  # type: ignore[valid-type]
    """Return volatility-related assumptions for a given fiscal year.

    Args:
        year: Year to query.

    Returns:
        Mapping from metric names to numeric values.
    """
    return list_yearly_volatility_metrics(year)


@_make_tool
def get_available_valuation_metrics_tool() -> List[str]:
    """Return all distinct valuation-metric names present in the database.

    Returns:
        List of metric names.
    """
    return get_available_valuation_metrics()


###############################################################################
# Public toolkit consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_grant_ids_for_year_tool,
    list_valuation_metrics_for_grant_tool,
    get_valuation_for_grant_tool,
    compute_average_tool,
    compute_percentage_decline_tool,
    list_yearly_volatility_metrics_tool,  # decoy
    get_available_valuation_metrics_tool,  # decoy
]
