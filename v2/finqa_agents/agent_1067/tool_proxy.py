from __future__ import annotations

"""tool_proxy.py

Expose the *augmented* finance-helper functions as *smolagents* compatible
TOOLS so that `agent_runner.py` can import and use them.

Every helper from tools_augmented.py is wrapped with the @_make_tool decorator
so that smolagents can auto-generate JSON schemas for their arguments and
return types.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw helper functions (business logic lives here) --------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_divisions as _list_all_divisions,
    list_all_metrics as _list_all_metrics,
    get_division_id as _get_division_id,
    get_metric_id as _get_metric_id,
    get_financial_value as _get_financial_value,
    list_metrics_for_division as _list_metrics_for_division,
    compute_percentage as _compute_percentage,
    round_to_whole as _round_to_whole,
    format_as_percentage_string as _format_as_percentage_string,
    get_random_operating_expense as _get_random_operating_expense,
    get_average_assets_for_division as _get_average_assets_for_division,
)

# ---------------------------------------------------------------------------
# Wrap each helper with the smolagents @_make_tool decorator -----------------
# ---------------------------------------------------------------------------

@_make_tool
def list_all_divisions() -> List[str]:
    """Return the names of all business divisions.

    Returns:
        Alphabetically sorted list of division names.
    """
    return _list_all_divisions()


@_make_tool
def list_all_metrics() -> List[str]:
    """Return every metric tracked in the finance database.

    Returns:
        Alphabetically sorted list of metric names.
    """
    return _list_all_metrics()


@_make_tool
def get_division_id(division_name: str) -> int:
    """Map a human-readable division name to its internal numeric ID.

    Args:
        division_name: Exact (case-sensitive) division label.
    Returns:
        Surrogate integer identifier.
    """
    return _get_division_id(division_name)


@_make_tool
def get_metric_id(metric_name: str) -> int:
    """Convert a metric name into its internal numeric ID.

    Args:
        metric_name: Exact metric label (case-sensitive).
    Returns:
        Integer primary key for the metric.
    """
    return _get_metric_id(metric_name)


@_make_tool
def get_financial_value(division_id: int, metric_id: int, year: int) -> float:
    """Return the numeric *value* for a given division / metric / year.

    Args:
        division_id: ID obtained from get_division_id().
        metric_id:   ID obtained from get_metric_id().
        year:        Fiscal year (e.g., 2010).
    Returns:
        Amount in millions of USD.
    """
    return _get_financial_value(division_id, metric_id, year)


@_make_tool
def list_metrics_for_division(division_name: str) -> List[str]:
    """List every metric available for the specified division.

    Args:
        division_name: Human-readable division name.
    Returns:
        Sorted list of metric names.
    """
    return _list_metrics_for_division(division_name)


@_make_tool
def compute_percentage(part: float, whole: float) -> float:
    """Compute (part / whole * 100).

    Args:
        part:  Numerator.
        whole: Denominator (must not be zero).
    Returns:
        Percentage as a float.
    """
    return _compute_percentage(part, whole)


@_make_tool
def round_to_whole(value: float) -> int:
    """Round a number to the nearest whole integer.

    Args:
        value: Value to round.
    Returns:
        Rounded integer.
    """
    return _round_to_whole(value)


@_make_tool
def format_as_percentage_string(value: float) -> str:
    """Format a number as a percentage string, e.g. 87 -> "87%".

    Args:
        value: Number to format (int or float).
    Returns:
        Percentage string with trailing "%".
    """
    return _format_as_percentage_string(value)


# ------------------------------ decoys -------------------------------------

@_make_tool
def get_random_operating_expense(year: int) -> float:
    """(Decoy) Return the operating expense for Corporate/Other.

    Args:
        year: Fiscal year.
    Returns:
        Operating expense in millions of USD.
    """
    return _get_random_operating_expense(year)


@_make_tool
def get_average_assets_for_division(division_name: str, year: int) -> float:
    """(Decoy) Return average assets for the given division and year.

    Args:
        division_name: Division name.
        year: Fiscal year.
    Returns:
        Average assets amount (millions of USD).
    """
    return _get_average_assets_for_division(division_name, year)


# ---------------------------------------------------------------------------
# Public list of tool callables consumed by agent_runner.py ------------------
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_divisions,
    list_all_metrics,
    get_division_id,
    get_metric_id,
    get_financial_value,
    list_metrics_for_division,
    compute_percentage,
    round_to_whole,
    format_as_percentage_string,
    # decoys
    get_random_operating_expense,
    get_average_assets_for_division,
]
