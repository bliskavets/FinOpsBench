from __future__ import annotations

"""Tool proxy that exposes the augmented-finance helper functions as
*smolagents* tools so that `agent_runner.py` can import and use them.

All wrappers are *thin* – they delegate the actual work to the functions
implemented in `tools_augmented.py`.  The only purpose of this file is to
attach the `@_make_tool` decorator so that *smolagents* can auto-generate JSON
schemas for every tool and therefore let the LLM call them at runtime.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_segment_id_by_name,
    get_metric_id_by_name,
    get_raw_financial_result,
    convert_value_to_millions_usd,
    calculate_percentage_change,
    list_all_segments,
    list_all_metrics,
    get_unit_multiplier,
)

###############################################################################
# Core, task-relevant helpers
###############################################################################


@_make_tool
def get_segment_id_by_name_tool(segment_name: str) -> int:  # noqa: D401
    """Return the integer primary-key ID for the given *business segment*.

    Args:
        segment_name: Plain-English name of the segment (e.g. "Institutional Client Services").

    Returns:
        Integer identifier used internally by the database.
    """

    return get_segment_id_by_name(segment_name)


@_make_tool
def get_metric_id_by_name_tool(metric_name: str) -> int:  # noqa: D401
    """Return the integer primary-key ID for the specified *financial metric*.

    Args:
        metric_name: Human-readable metric name (e.g. "Pre-Tax Earnings").

    Returns:
        Integer identifier used internally by the database.
    """

    return get_metric_id_by_name(metric_name)


@_make_tool
def get_raw_financial_result_tool(segment_id: int, metric_id: int, year: int) -> Dict[str, float | str]:  # noqa: D401,E501
    """Fetch the *raw* numeric value and its measurement unit from the database.

    Args:
        segment_id: ID of the business segment.
        metric_id:  ID of the financial metric.
        year:       Fiscal year of interest (e.g. 2014).

    Returns:
        A dictionary with two keys:
            value – float  • the raw numeric amount as stored.
            unit  – str    • the unit key (e.g. "thousands_usd").
    """

    value, unit = get_raw_financial_result(segment_id, metric_id, year)
    return {"value": value, "unit": unit}


@_make_tool
def convert_value_to_millions_usd_tool(raw_value: float, unit_name: str) -> float:  # noqa: D401
    """Convert *raw_value* expressed in *unit_name* to **millions of USD**.

    Args:
        raw_value: Numeric value retrieved from the DB.
        unit_name: Unit of *raw_value* (e.g. "thousands_usd").

    Returns:
        The amount in millions of U.S. dollars.
    """

    return convert_value_to_millions_usd(raw_value, unit_name)


@_make_tool
def calculate_percentage_change_tool(current_value: float, previous_value: float) -> float:  # noqa: D401
    """Calculate the percentage change from *previous_value* to *current_value*.

    Args:
        current_value: More recent datapoint.
        previous_value: Baseline datapoint to compare against.

    Returns:
        Percentage change (positive for growth, negative for decline).
    """

    return calculate_percentage_change(current_value, previous_value)

###############################################################################
# Optional / supplementary helpers – not needed for the optimal reasoning path
###############################################################################


@_make_tool
def list_all_segments_tool() -> List[str]:  # noqa: D401
    """Return a list of *all* business-segment names in the database."""

    return list_all_segments()


@_make_tool
def list_all_metrics_tool() -> List[str]:  # noqa: D401
    """Return a list of *all* financial-metric names in the database."""

    return list_all_metrics()


@_make_tool
def get_unit_multiplier_tool(unit_name: str) -> float:  # noqa: D401
    """Return the multiplier that converts *unit_name* amounts to millions of USD.

    Args:
        unit_name: Unit key as stored in the DB (e.g. "billions_usd").

    Returns:
        Multiplicative factor (float).
    """

    return get_unit_multiplier(unit_name)

###############################################################################
# Aggregate the public tools so that agent_runner.py can import them directly
###############################################################################

TOOLS = [
    get_segment_id_by_name_tool,
    get_metric_id_by_name_tool,
    get_raw_financial_result_tool,
    convert_value_to_millions_usd_tool,
    calculate_percentage_change_tool,
    # Optional helpers
    list_all_segments_tool,
    list_all_metrics_tool,
    get_unit_multiplier_tool,
]
