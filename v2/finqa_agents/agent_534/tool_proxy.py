from __future__ import annotations

"""tool_proxy.py
Expose the underlying helpers in *tools_augmented.py* as smolagents-compatible
Tool objects so that `agent_runner.py` can import and use them transparently.

Each wrapper simply forwards the call to the real implementation but provides a
clear docstring so `smolagents` can automatically derive the JSON schema that
LLMs need for function-calling.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool  # decorator used by smolagents

# ---------------------------------------------------------------------------
# Import the raw helper functions from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_reporting_dates,
    list_business_lines,
    get_vehicle_count,
    compute_ratio,
    get_average_age,
    list_metrics_for_business,
    get_co2_emissions,
)

# ---------------------------------------------------------------------------
# Wrap each helper with @_make_tool so that smolagents recognises it
# ---------------------------------------------------------------------------


@_make_tool
def list_all_reporting_dates_tool() -> List[str]:  # noqa: D401
    """Return every distinct reporting date present in the database.

    Returns:
        list[str]: ISO dates in the format ``YYYY-MM-DD``.
    """

    return list_all_reporting_dates()


@_make_tool
def list_business_lines_tool() -> List[str]:  # noqa: D401
    """Return all business-line names for which any metric is recorded.

    Returns:
        list[str]: Business-line names.
    """

    return list_business_lines()


@_make_tool
def get_vehicle_count_tool(business_line: str, as_of_date: str) -> int:  # noqa: D401
    """Return the number of vehicles for *business_line* on *as_of_date*.

    Args:
        business_line (str): Exact business-line name (case-insensitive tolerated).
        as_of_date (str):    Reporting date in ISO ``YYYY-MM-DD`` format.

    Returns:
        int: Vehicle count (metric_type = ``num_vehicles``).
    """

    return get_vehicle_count(business_line, as_of_date)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 1) -> str:  # noqa: D401
    """Compute ``numerator / denominator`` formatted to *decimals* decimal places.

    Args:
        numerator (float):   Numerator value.
        denominator (float): Denominator value (must be non-zero).
        decimals (int, optional): Number of decimal places. Defaults to 1.

    Returns:
        str: Formatted ratio with a trailing ``.0`` stripped when *decimals* is 1.
    """

    return compute_ratio(numerator, denominator, decimals)


# ----------------------------- Distractor tools -----------------------------

@_make_tool
def get_average_age_tool(business_line: str, as_of_date: str) -> float:  # noqa: D401
    """Return the average vehicle age (years) – primarily a distractor.

    Args:
        business_line (str): Business-line name.
        as_of_date (str):    Reporting date (``YYYY-MM-DD``).

    Returns:
        float: Average vehicle age in years.
    """

    return get_average_age(business_line, as_of_date)


@_make_tool
def list_metrics_for_business_tool(business_line: str, as_of_date: str) -> Dict[str, float]:  # noqa: D401
    """Return a mapping of all metric types & values for *business_line* on *as_of_date*.

    Args:
        business_line (str): Business-line name.
        as_of_date (str):    Reporting date (``YYYY-MM-DD``).

    Returns:
        dict[str, float]: Mapping from ``metric_type`` to ``metric_value``.
    """

    return list_metrics_for_business(business_line, as_of_date)


@_make_tool
def get_co2_emissions_tool(business_line: str, as_of_date: str) -> float:  # noqa: D401
    """Return the CO₂ emissions figure (kg) for the specified parameters.

    Args:
        business_line (str): Business-line name.
        as_of_date (str):    Reporting date (``YYYY-MM-DD``).

    Returns:
        float: CO₂ emissions in kilograms.
    """

    return get_co2_emissions(business_line, as_of_date)


# ---------------------------------------------------------------------------
# Public export expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_reporting_dates_tool,
    list_business_lines_tool,
    get_vehicle_count_tool,
    compute_ratio_tool,
    get_average_age_tool,
    list_metrics_for_business_tool,
    get_co2_emissions_tool,
]
