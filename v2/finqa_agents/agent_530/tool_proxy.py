from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions from *tools_augmented.py* as smolagents **Tool**
objects.  Each wrapper function follows the Google-style docstring convention
so that *smolagents* can automatically derive a JSON schema from the type
hints plus the **Args / Returns** sections.

The list `TOOLS` at the bottom is what `agent_runner.py` imports to wire the
LLM agent to the available tools.
"""

from typing import List, Dict, Tuple

from smolagents.tools import tool as _make_tool  # decorator that registers a Tool

# ---------------------------------------------------------------------------
# Import bare helper functions ------------------------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_instruments,
    list_available_metrics,
    get_metric_value,
    calculate_percentage_growth,
    get_year_cpi,
    get_all_metrics_for_year,
)

# ---------------------------------------------------------------------------
# Tool wrappers – each has **full** Google-style docstring with Args / Returns
# ---------------------------------------------------------------------------


@_make_tool
def search_instruments_tool(keyword: str) -> List[Tuple[int, str]]:
    """Find financial instruments whose names contain *keyword*.

    Args:
        keyword: A case-insensitive substring to search for in instrument
            names.

    Returns:
        A list of tuples ``(instrument_id, name)`` sorted by *instrument_id*.
    """
    return search_instruments(keyword)


@_make_tool
def list_available_metrics_tool(instrument_id: int) -> List[str]:
    """List all metric names recorded for an instrument.

    Args:
        instrument_id: The numerical identifier of the instrument whose
            metrics should be listed.

    Returns:
        A list of metric names (strings) sorted alphabetically.
    """
    return list_available_metrics(instrument_id)


@_make_tool
def get_metric_value_tool(instrument_id: int, year: int, metric: str) -> float:
    """Retrieve a single metric value.

    Args:
        instrument_id: Numeric identifier of the instrument.
        year: Four-digit fiscal year (e.g. ``2014``).
        metric: Name of the metric, e.g. ``"grant_fair_value_per_share"``.

    Returns:
        The metric value as a floating-point number.
    """
    return get_metric_value(instrument_id, year, metric)


@_make_tool
def calculate_percentage_growth_tool(
    old_value: float, new_value: float, precision: int = 1
) -> str:
    """Calculate percentage growth and format it with a percent sign.

    Args:
        old_value: Baseline value (denominator).
        new_value: Comparison value (numerator).
        precision: Number of decimal places to include in the result
            (default ``1``).

    Returns:
        A string such as ``"13.3%"`` representing the growth rate rounded to
        *precision* decimal places.
    """
    return calculate_percentage_growth(old_value, new_value, precision)


# ------------------------ Supplementary / distractor tools ------------------


@_make_tool
def get_year_cpi_tool(year: int) -> float:
    """Return the synthetic Consumer Price Index (CPI) for *year*.

    Args:
        year: Four-digit calendar year.

    Returns:
        The CPI value expressed as a float.
    """
    return get_year_cpi(year)


@_make_tool
def get_all_metrics_for_year_tool(instrument_id: int, year: int) -> Dict[str, float]:
    """Fetch all metric/value pairs for an instrument in a given year.

    Args:
        instrument_id: Numeric identifier of the instrument.
        year: Four-digit fiscal year.

    Returns:
        A dictionary mapping ``metric → value`` for the specified instrument
        and year.
    """
    return get_all_metrics_for_year(instrument_id, year)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    search_instruments_tool,
    list_available_metrics_tool,
    get_metric_value_tool,
    calculate_percentage_growth_tool,
    # distractor tools ----------------------------------------------------
    get_year_cpi_tool,
    get_all_metrics_for_year_tool,
]
