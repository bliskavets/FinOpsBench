from __future__ import annotations

"""tool_proxy.py
This module exposes the same high-level analytical helpers defined in
*tools_augmented.py* but wraps each of them with the `@tool` decorator from
HuggingFace’s *smolagents* library so that an external script (agent_runner.py)
can import a ready-to-use `TOOLS` list.
"""

from typing import Dict, List, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the pure business-logic functions that actually do the work.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_fiscal_year_end_date,
    list_available_share_metrics,
    get_share_metric,
    list_dilutive_equivalent_sources,
    get_dilutive_equivalent_by_source,
    get_all_dilutive_equivalents,
    list_misc_financial_items,
    get_misc_financial_item_value,
    ratio_to_percentage,
)

###############################################################################
# Each toolbox function is wrapped below so the LLM agent can invoke it via   #
# structured tool calls.  The wrappers do **no additional processing** – they #
# merely forward parameters and results.                                      #
###############################################################################


@_make_tool
def get_fiscal_year_end_date_tool(year: int) -> str:
    """Return the fiscal year-end date (ISO `YYYY-MM-DD`) for *year*.

    Args:
        year: Fiscal year (e.g. ``2014``).

    Returns:
        The year-end date as an ISO-formatted string.
    """
    return get_fiscal_year_end_date(year)


@_make_tool
def list_available_share_metrics_tool(year: int) -> List[str]:
    """Return all share-metric codes stored for *year*.

    Args:
        year: Fiscal year to examine.

    Returns:
        A list of metric code strings.
    """
    return list_available_share_metrics(year)


@_make_tool
def get_share_metric_tool(year: int, metric_code: str) -> int:
    """Return the value (in thousands of shares) for *metric_code* in *year*.

    Args:
        year: Fiscal year (e.g. ``2014``).
        metric_code: Metric identifier such as ``"AVG_DILUTED"``.

    Returns:
        Metric value in *thousands of shares*.
    """
    return get_share_metric(year, metric_code)


@_make_tool
def list_dilutive_equivalent_sources_tool(year: int) -> List[str]:
    """List all codes describing sources of dilutive share equivalents recorded for *year*.

    Args:
        year: Fiscal year to inspect.

    Returns:
        List of source codes (e.g. ``["SBP", "CONVERTIBLE_NOTES"]``).
    """
    return list_dilutive_equivalent_sources(year)


@_make_tool
def get_dilutive_equivalent_by_source_tool(year: int, source_code: str) -> int:
    """Return dilutive share equivalents (in thousands) originating from *source_code*.

    Args:
        year: Fiscal year (e.g. ``2014``).
        source_code: Dilution source code such as ``"SBP"``.

    Returns:
        Number of dilutive share equivalents in *thousands*.
    """
    return get_dilutive_equivalent_by_source(year, source_code)


@_make_tool
def get_all_dilutive_equivalents_tool(year: int) -> Dict[str, int]:
    """Return a mapping ``source_code → equiv_value`` for all dilutive sources in *year*.

    Args:
        year: Fiscal year.

    Returns:
        Dictionary with values expressed in thousands of shares.
    """
    return get_all_dilutive_equivalents(year)


# ---------------------------------------------------------------------------
# Miscellaneous / distraction tools – not essential for the main question
# ---------------------------------------------------------------------------


@_make_tool
def list_misc_financial_items_tool(year: int) -> List[str]:
    """Return names of miscellaneous financial items stored for *year*.

    Args:
        year: Fiscal year.

    Returns:
        List of item names.
    """
    return list_misc_financial_items(year)


@_make_tool
def get_misc_financial_item_value_tool(year: int, item: str) -> float:
    """Return the value for a miscellaneous financial *item* in *year*.

    Args:
        year: Fiscal year.
        item: Item identifier returned by ``list_misc_financial_items_tool``.

    Returns:
        Floating-point value (unit depends on the item).
    """
    return get_misc_financial_item_value(year, item)


# ---------------------------------------------------------------------------
# Generic maths helper
# ---------------------------------------------------------------------------


@_make_tool
def ratio_to_percentage_tool(
    numerator: Union[int, float],
    denominator: Union[int, float],
    decimals: int = 2,
) -> str:
    """Convert ``numerator / denominator`` to a percentage string.

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator (must be non-zero).
        decimals: Number of decimal places to keep (default ``2``).

    Returns:
        Percentage string (e.g. ``"2.23%"``).
    """
    return ratio_to_percentage(numerator, denominator, decimals)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_fiscal_year_end_date_tool,
    list_available_share_metrics_tool,
    get_share_metric_tool,
    list_dilutive_equivalent_sources_tool,
    get_dilutive_equivalent_by_source_tool,
    get_all_dilutive_equivalents_tool,
    list_misc_financial_items_tool,      # distraction
    get_misc_financial_item_value_tool,  # distraction
    ratio_to_percentage_tool,
]