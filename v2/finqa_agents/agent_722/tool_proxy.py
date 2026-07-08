"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
This module exposes the list `TOOLS` expected by *agent_runner.py*.
Each entry is a function that has been wrapped with the
`@smolagents.tools.tool` decorator so that the *smolagents* runtime can
invoke it through the JSON-based tool-calling protocol.

Every wrapper simply forwards the call to the corresponding helper in
`tools_augmented.py`; no extra logic is added.  The doc-strings strictly
follow the format required by *smolagents* (an "Args:" section for every
parameter and a "Returns:" section) so that automatic schema generation
succeeds.
"""
from __future__ import annotations

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_metric_id_by_name,
    get_year_id,
    get_financial_value_with_unit,
    convert_to_millions,
    get_metric_value_in_millions,
    compute_percentage_change,
    list_available_metrics,
    get_random_financial_value,
)

###############################################################################
#                               Core wrappers                                 #
###############################################################################

@_make_tool
def get_metric_id_by_name_tool(metric_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a given metric.

    Args:
        metric_name: Exact string stored in the ``financial_metrics`` table.

    Returns:
        The ``metric_id`` integer acting as surrogate key.
    """
    return get_metric_id_by_name(metric_name)


@_make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Map a calendar year to its surrogate ``year_id`` value.

    Args:
        calendar_year: Four-digit calendar year (e.g., 2016).

    Returns:
        The corresponding ``year_id`` integer from the ``years`` table.
    """
    return get_year_id(calendar_year)


@_make_tool
def get_financial_value_with_unit_tool(calendar_year: int, metric_name: str) -> Dict[str, Any]:
    """Fetch the raw amount and its unit for a specific *year* & *metric*.

    Args:
        calendar_year: Four-digit fiscal year of interest.
        metric_name: Name of the metric to retrieve.

    Returns:
        A dictionary with keys ``amount`` (float) and ``unit`` (str).
    """
    amount, unit = get_financial_value_with_unit(calendar_year, metric_name)
    return {"amount": amount, "unit": unit}


@_make_tool
def convert_to_millions_tool(amount: float, unit: str) -> float:
    """Convert *amount* expressed in *unit* into **millions** of USD.

    Args:
        amount: Numeric amount recorded in the database.
        unit:  Unit string as stored alongside the amount (e.g., "kUSD").

    Returns:
        Value converted to millions of USD.
    """
    return convert_to_millions(amount, unit)


@_make_tool
def get_metric_value_in_millions_tool(calendar_year: int, metric_name: str) -> float:
    """Convenience wrapper that returns the metric value already in millions.

    Args:
        calendar_year: Target fiscal year.
        metric_name: Metric whose value is requested.

    Returns:
        Metric value expressed in millions of USD.
    """
    return get_metric_value_in_millions(calendar_year, metric_name)


@_make_tool
def compute_percentage_change_tool(previous: float, current: float, precision: int = 1) -> str:
    """Compute and pretty-print the percentage change from *previous* to *current*.

    Args:
        previous: Base value (denominator).
        current:  New value (numerator).
        precision: Number of decimal places to keep (default 1).

    Returns:
        A percentage string such as "1.9%".
    """
    return compute_percentage_change(previous, current, precision)

###############################################################################
#                           Distraction wrappers                              #
###############################################################################
@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return a list of every metric stored in the database.

    Args:
    Returns:
        List of metric names.  Mainly a distractor.
    """
    return list_available_metrics()


@_make_tool
def get_random_financial_value_tool(calendar_year: int) -> Dict[str, Any]:
    """Pick a random financial value for the specified year (for distraction).

    Args:
        calendar_year: Year from which to sample.

    Returns:
        A dict with ``metric_name``, ``amount`` and ``unit`` keys.
    """
    name, amount, unit = get_random_financial_value(calendar_year)
    return {"metric_name": name, "amount": amount, "unit": unit}

###############################################################################
#                           Public export list                                #
###############################################################################

TOOLS = [
    get_metric_id_by_name_tool,
    get_year_id_tool,
    get_financial_value_with_unit_tool,
    convert_to_millions_tool,
    get_metric_value_in_millions_tool,
    compute_percentage_change_tool,
    # --- extras / distractors ---
    list_available_metrics_tool,
    get_random_financial_value_tool,
]

__all__ = ["TOOLS"]