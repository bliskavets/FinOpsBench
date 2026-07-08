from __future__ import annotations

"""tool_proxy.py – Wrap every helper in *tools_augmented.py* with the
`@_make_tool` decorator expected by Hugging-Face’s *smolagents* so that the
external `agent_runner.py` can import and use them transparently.

All wrappers include **complete docstrings** (argument / return descriptions)
so that *smolagents* can auto-generate the JSON-schemas required for tool
calling.  The list `TOOLS` contains every wrapped function.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_entity_id,
    get_metric_id,
    get_period_id,
    get_metric_value_by_ids,
    calculate_percentage_change,
    format_percentage,
    list_all_metric_names,
    get_random_competitor_values,
)

###############################################################################
#                     Core problem-solving tool wrappers                      #
###############################################################################

@_make_tool
def get_entity_id_tool(entity_name: str) -> int:
    """Return the internal numeric identifier for the specified *entity*.

    Args:
        entity_name: Human-readable entity name, e.g. ``"Citi"``.
    Returns:
        Integer primary-key corresponding to the entity.
    """
    return get_entity_id(entity_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal numeric identifier for the specified *metric*.

    Args:
        metric_name: Canonical metric name, e.g. ``"hqla_excess_net_outflows"``.
    Returns:
        Integer primary-key corresponding to the metric.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_period_id_tool(year: int, quarter: int = 4) -> int:
    """Return the internal numeric identifier for a (year, quarter) period.

    Args:
        year: Calendar year (e.g. ``2017``).
        quarter: Fiscal quarter **1-4** (default ``4`` for Dec-31 year-end).
    Returns:
        Integer primary-key for the period.
    """
    return get_period_id(year, quarter=quarter)


@_make_tool
def get_metric_value_by_ids_tool(entity_id: int, metric_id: int, period_id: int) -> float:
    """Fetch the metric value (in **billions USD**) for *(entity, metric, period)*.

    Args:
        entity_id: Entity primary-key.
        metric_id: Metric primary-key.
        period_id: Period primary-key.
    Returns:
        Numeric value (float) stored in the database.
    """
    return get_metric_value_by_ids(entity_id, metric_id, period_id)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float, decimals: int = 1) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: Current / updated value.
        old_value: Baseline / prior value.
        decimals: Number of decimal places to round to (default ``1``).
    Returns:
        Percentage change rounded to ``decimals`` decimal places.
    """
    return calculate_percentage_change(new_value, old_value, decimals=decimals)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Convert a numeric percentage into a human-readable string (e.g. ``"15.1%"``).

    Args:
        value: Numeric percentage to be formatted, e.g. ``15.1``.
        decimals: Number of decimal places to include in the output (default ``1``).
    Returns:
        A string with the percentage symbol appended, e.g. ``"15.1%"``.
    """
    return format_percentage(value, decimals=decimals)

###############################################################################
#                       Optional / distraction wrappers                       #
###############################################################################

@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return the names of every metric present in the database.

    Args:
    Returns:
        A list containing the canonical names of all metrics (alphabetically sorted).
    """
    return list_all_metric_names()


@_make_tool
def get_random_competitor_values_tool(metric_name: str) -> List[Tuple[str, float]]:
    """Return competitor values for the requested *metric* (noise tool).

    Args:
        metric_name: Canonical metric name for which competitor data are requested.
    Returns:
        A list of tuples ``(competitor_name, metric_value)`` with values in billions USD.
    """
    return get_random_competitor_values(metric_name)

###############################################################################
#                                Registry                                     #
###############################################################################

TOOLS = [
    get_entity_id_tool,
    get_metric_id_tool,
    get_period_id_tool,
    get_metric_value_by_ids_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
    # Distraction utilities --------------------------------------------------
    list_all_metric_names_tool,
    get_random_competitor_values_tool,
]
