from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Public tool wrappers for the synthetic-finance environment.

The evaluation harness (``agent_runner.py``) simply imports the
``TOOLS`` list defined here and passes it to *smolagents*.  Every
function in that list must therefore:
  • be decorated with ``@smolagents.tools.tool`` so that the library can
    auto-generate a JSON schema for tool-calling.
  • provide a **fully-specified docstring**, including *Args* / *Returns*
    sections for every parameter, otherwise schema generation fails.

All heavy lifting is performed in ``tools_augmented.py``; the wrappers
below merely expose those functions in an LLM-friendly, documented form.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_metric_id,
    get_region_id,
    get_year_id,
    get_production_metric_value,
    subtract,
    list_available_metrics,
    list_available_regions,
    list_available_years,
)

###############################################################################
# Primary business-logic tools
###############################################################################


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401 – thin wrapper
    """Return the internal *metric_id* for a given production metric.

    Args:
        metric_name: Human-readable metric label (e.g., ``"sour_pct"``).

    Returns:
        Integer surrogate key representing the requested metric in the
        data warehouse.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_region_id_tool(region_name: str) -> int:
    """Return the internal *region_id* for a geographic region.

    Args:
        region_name: Name of the region, such as ``"US"`` or ``"Canada"``.

    Returns:
        Integer surrogate key for the specified region.
    """

    return get_region_id(region_name)


@_make_tool
def get_year_id_tool(fiscal_year: int) -> int:
    """Convert a four-digit calendar year to an internal *year_id*.

    Args:
        fiscal_year: Calendar year expressed as an integer (e.g., ``2012``).

    Returns:
        Surrogate key representing the supplied fiscal year.
    """

    return get_year_id(fiscal_year)


@_make_tool
def get_production_metric_value_tool(year_id: int, metric_id: int, region_id: int) -> int:  # noqa: E501
    """Retrieve the stored value for a (year, metric, region) combination.

    Args:
        year_id: Surrogate key for the fiscal year (obtain via
            ``get_year_id_tool``).
        metric_id: Surrogate key for the production metric (obtain via
            ``get_metric_id_tool``).
        region_id: Surrogate key for the geographic region (obtain via
            ``get_region_id_tool``).

    Returns:
        Integer value recorded in the fact table for the specified triple.
    """

    return get_production_metric_value(year_id, metric_id, region_id)


@_make_tool
def subtract_tool(minuend: int, subtrahend: int) -> int:
    """Return the arithmetic difference *minuend – subtrahend*.

    Args:
        minuend: Value to subtract **from**.
        subtrahend: Value that will be subtracted.

    Returns:
        Result of the subtraction as an integer.
    """

    return subtract(minuend, subtrahend)

###############################################################################
# Discovery helpers – optional / nice-to-have
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """List all production metric names present in the warehouse.

    Args:
        None

    Returns:
        A list of metric names (unordered).
    """

    return list_available_metrics()


@_make_tool
def list_available_regions_tool() -> List[str]:
    """List all geographic regions present in the warehouse.

    Args:
        None

    Returns:
        A list of region names (unordered).
    """

    return list_available_regions()


@_make_tool
def list_available_years_tool() -> List[int]:
    """List all fiscal years available in the warehouse.

    Args:
        None

    Returns:
        A list of four-digit fiscal years in ascending order.
    """

    return list_available_years()

###############################################################################
# TOOLS list – imported by *agent_runner.py*
###############################################################################

TOOLS = [
    # Core tools
    get_metric_id_tool,
    get_region_id_tool,
    get_year_id_tool,
    get_production_metric_value_tool,
    subtract_tool,
    # Discovery tools (extra but harmless)
    list_available_metrics_tool,
    list_available_regions_tool,
    list_available_years_tool,
]
