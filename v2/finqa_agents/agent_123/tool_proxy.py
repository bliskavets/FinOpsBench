from __future__ import annotations

"""tool_proxy.py – exposes database helper functions as *smolagents* tools.

The *agent_runner.py* script imports the variable ``TOOLS`` from this module
and passes it to ``smolagents.ToolCallingAgent``.  Each entry in ``TOOLS`` is a
callable decorated with ``@smolagents.tools.tool`` so the framework can build a
JSON-schema description automatically.
"""

from typing import Dict, List

# ---------------------------------------------------------------------------
# 1️⃣  Make sure the SQLite database (augmented schema) exists BEFORE any tool
#     tries to query it.  The generator is idempotent – running it multiple
#     times is harmless.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_database

create_augmented_database()

# ---------------------------------------------------------------------------
# 2️⃣  Runtime imports – public tool layer & smolagents decorator
# ---------------------------------------------------------------------------
import tools_augmented as _t  # Public API wrapping the DB
from smolagents.tools import tool as _make_tool

###############################################################################
#                           WRAPPER FUNCTIONS                                 #
###############################################################################
# For every *public* function in tools_augmented.__all__, we create a thin
# wrapper that simply forwards the call.  The wrapper carries a detailed
# docstring understood by smolagents for generating schemas.
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all financial metric names stored in the database.

    Returns:
        A list of metric names available, sorted alphabetically.
    """

    return _t.list_available_metrics()


@_make_tool
def get_years_for_metric_tool(metric_name: str) -> List[int]:
    """Return the fiscal years for which *metric_name* is present.

    Args:
        metric_name: Name of the financial metric (e.g., "operating_income").

    Returns:
        Sorted list of fiscal years containing the metric.
    """

    return _t.get_years_for_metric(metric_name)


@_make_tool
def get_metric_value_for_year_tool(metric_name: str, year: int) -> float:
    """Fetch the numeric value of *metric_name* for a given year.

    Args:
        metric_name: Financial metric to look up.
        year: Fiscal year (e.g., 2014).

    Returns:
        The metric value as a float.
    """

    return _t.get_metric_value_for_year(metric_name, year)


@_make_tool
def get_metric_values_tool(metric_name: str) -> Dict[int, float]:
    """Return {year: value} mapping for *metric_name* across all years.

    Args:
        metric_name: The financial metric whose history is requested.

    Returns:
        Dictionary mapping fiscal year to metric value.
    """

    return _t.get_metric_values(metric_name)


@_make_tool
def calculate_percentage_change_tool(
    new_value: float, old_value: float, decimal_places: int = 1
) -> str:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        new_value: More recent value.
        old_value: Baseline or earlier value.
        decimal_places: Precision of the formatted percentage (default 1).

    Returns:
        Percentage change formatted as a string (e.g., "7.5%").
    """

    return _t.calculate_percentage_change(new_value, old_value, decimal_places)


###############################################################################
# Optional / distractor tools – not needed for the optimal plan but exposed  #
###############################################################################


@_make_tool
def get_segment_revenue_tool(segment_name: str, year: int) -> float:
    """Return revenue for a business segment in a specified year (millions).

    Args:
        segment_name: Name of the segment (case-sensitive).
        year: Fiscal year.

    Returns:
        Segment revenue in millions of USD.
    """

    return _t.get_segment_revenue(segment_name, year)


@_make_tool
def list_segments_tool() -> List[str]:
    """List all business segments stored in the database.

    Returns:
        List of segment names.
    """

    return _t.list_segments()


###############################################################################
# Aggregate wrappers into the TOOLS list expected by *agent_runner.py*        #
###############################################################################

TOOLS = [
    list_available_metrics_tool,
    get_years_for_metric_tool,
    get_metric_value_for_year_tool,
    get_metric_values_tool,
    calculate_percentage_change_tool,
    # Distractor tools
    get_segment_revenue_tool,
    list_segments_tool,
]
