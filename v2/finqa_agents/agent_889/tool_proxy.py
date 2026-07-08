from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the *augmented* financial-analysis helpers contained in
``tools_augmented.py`` as smol-agents compatible tools.  Each wrapper function
is decorated with ``@_make_tool`` so that the smol-agents runtime can discover
its signature and docstring automatically.

The resulting list ``TOOLS`` is imported by *agent_runner.py* when it builds
the LLM agent.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific implementation layer
# ---------------------------------------------------------------------------
import tools_augmented as _t

###############################################################################
# Core analytical helpers – *needed* for the correct reasoning path
###############################################################################

@_make_tool
def list_available_metric_codes_tool() -> List[str]:
    """Return every financial metric code stored in the catalog.

    Returns:
        A list of strings such as ``["OPMARGIN", "REVENUE", ...]``.
    """

    return _t.list_available_metric_codes()


@_make_tool
def get_metric_name_tool(metric_code: str) -> str:
    """Translate a metric code (e.g. ``"OPMARGIN"``) to its full name.

    Args:
        metric_code: Short metric identifier.
    Returns:
        Descriptive metric name.
    """

    return _t.get_metric_name(metric_code)


@_make_tool
def list_fiscal_years_tool(analysis_only: bool = True, descending: bool = True) -> List[int]:
    """List fiscal years contained in the dataset.

    Args:
        analysis_only: If ``True`` (default) exclude distractor years.
        descending: If ``True`` (default) sort newest-to-oldest.
    Returns:
        List of fiscal-year integers.
    """

    return _t.list_fiscal_years(analysis_only=analysis_only, descending=descending)


@_make_tool
def get_year_attributes_tool(year: int) -> Dict[str, Any]:
    """Return meta-information for a given fiscal year.

    Args:
        year: Fiscal year, e.g. 2014.
    Returns:
        Dictionary with keys like ``description`` and ``include_in_analysis``.
    """

    return _t.get_year_attributes(year)


@_make_tool
def fetch_metric_value_tool(year: int, metric_code: str) -> float:
    """Retrieve the *yearly* numeric value for a metric.

    Args:
        year: Fiscal year.
        metric_code: Metric identifier such as ``"OPMARGIN"``.
    Returns:
        Numeric value as ``float``.
    """

    return _t.fetch_metric_value(year, metric_code)


@_make_tool
def calculate_average_tool(values: List[float]) -> float:
    """Arithmetic mean of a list of numbers.

    Args:
        values: Sequence of floats.
    Returns:
        Average value.
    """

    return _t.calculate_average(values)


@_make_tool
def calculate_median_tool(values: List[float]) -> float:
    """Median of a list (mostly a decoy helper).

    Args:
        values: Sequence of floats.
    Returns:
        Median value.
    """

    return _t.calculate_median(values)


@_make_tool
def absolute_difference_tool(a: float, b: float, decimals: int = 2) -> float:
    """Absolute difference ``|a − b|`` rounded to a specified precision.

    Args:
        a: First value.
        b: Second value.
        decimals: Number of decimal places (default 2).
    Returns:
        Rounded absolute difference.
    """

    return _t.absolute_difference(a, b, decimals=decimals)


@_make_tool
def format_percentage_tool(value: float) -> str:
    """Convert a float to a percentage string (e.g. ``0.87 → "0.87%"``).

    Args:
        value: Numeric value.
    Returns:
        Percentage string.
    """

    return _t.format_percentage(value)

###############################################################################
# Supplemental / noise tools – included to mirror full tool surface
###############################################################################

@_make_tool
def list_quarters_tool() -> List[int]:
    """Return the valid quarter identifiers (always ``[1, 2, 3, 4]``)."""

    return _t.list_quarters()


@_make_tool
def fetch_quarterly_metric_value_tool(year: int, quarter: int, metric_code: str) -> float:
    """Quarter-granularity metric value (primarily a distractor).

    Args:
        year: Fiscal year.
        quarter: Quarter number (1-4).
        metric_code: Metric code, e.g. ``"OPMARGIN"``.
    Returns:
        Numeric value for the requested quarter.
    """

    return _t.fetch_quarterly_metric_value(year, quarter, metric_code)


@_make_tool
def get_random_scenario_note_tool() -> str:
    """Return one random narrative note from the scenario (pure noise)."""

    return _t.get_random_scenario_note()

###############################################################################
# Export list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    # core
    list_available_metric_codes_tool,
    get_metric_name_tool,
    list_fiscal_years_tool,
    get_year_attributes_tool,
    fetch_metric_value_tool,
    calculate_average_tool,
    calculate_median_tool,
    absolute_difference_tool,
    format_percentage_tool,
    # decoys / supplementary
    list_quarters_tool,
    fetch_quarterly_metric_value_tool,
    get_random_scenario_note_tool,
]