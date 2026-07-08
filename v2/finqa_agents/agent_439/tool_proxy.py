from __future__ import annotations

"""
tool_proxy.py
-------------
This module exposes the helper functions defined in *tools_augmented.py*
through the @_make_tool decorator provided by the *smolagents* library.  The
resulting wrappers supply JSON-serialisable schemas that a
`smolagents.ToolCallingAgent` can use at run-time.

Every public function that the system-prompt lists is wrapped, namely:
    1. list_available_years
    2. list_rating_categories
    3. list_exposure_metrics
    4. get_exposure_value
    5. compute_ratio
    6. convert_millions_to_billions
    7. average_exposure
    8. top_categories_by_exposure

The TOOLS list at the bottom is what *agent_runner.py* imports.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_years,
    list_rating_categories,
    list_exposure_metrics,
    get_exposure_value,
    compute_ratio,
    convert_millions_to_billions,
    average_exposure,
    top_categories_by_exposure,
)

###############################################################################
# Wrapper definitions – each is decorated so the agent can invoke it.
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years that have any derivative-exposure data.

    Args:
    Returns:
        A list of distinct years (ascending order).
    """

    return list_available_years()


@_make_tool
def list_rating_categories_tool(year: Optional[int] = None) -> List[str]:
    """List rating buckets that appear in the dataset.

    Args:
        year: If provided, restrict the list to buckets that have data in the
              specified *year*.  If ``None`` (default), the buckets across all
              years are returned.

    Returns:
        A list of rating-category strings sorted alphabetically.
    """

    return list_rating_categories(year=year)


@_make_tool
def list_exposure_metrics_tool() -> List[str]:
    """Return the canonical names of exposure metrics stored in the database.

    Args:
    Returns:
        A list of metric identifiers (e.g., "net_all_collateral", "gross").
    """

    return list_exposure_metrics()


@_make_tool
def get_exposure_value_tool(rating_category: str, metric_name: str, year: int) -> Optional[float]:
    """Fetch a single exposure figure (in millions of USD).

    Args:
        rating_category: The human-readable bucket description (e.g.,
            "AAA/AAA to AA-/AA3").
        metric_name:     The metric identifier (e.g., "net_all_collateral").
        year:            Fiscal year of interest (e.g., 2016).

    Returns:
        The exposure value in millions of USD, or ``None`` if absent.
    """

    return get_exposure_value(rating_category, metric_name, year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Return *numerator / denominator* rounded to ``precision`` decimal places.

    Args:
        numerator:   Dividend in the ratio.
        denominator: Divisor in the ratio (must be non-zero).
        precision:   Number of decimal places to round to (default: 2).

    Returns:
        The rounded ratio as a float.
    """

    return compute_ratio(numerator, denominator, precision)


@_make_tool
def convert_millions_to_billions_tool(value_in_millions: float, precision: int = 3) -> float:
    """Convert a number from millions of USD to billions of USD.

    Args:
        value_in_millions: Amount expressed in millions.
        precision:         Number of decimal places in the output (default: 3).

    Returns:
        The value expressed in billions, rounded accordingly.
    """

    return convert_millions_to_billions(value_in_millions, precision)


@_make_tool
def average_exposure_tool(
    rating_category: str,
    metric_name: str,
    start_year: int,
    end_year: int,
) -> Optional[float]:
    """Compute the average exposure across an inclusive year span.

    Args:
        rating_category: Rating bucket (e.g., "BBB+/Baa1 to BBB-/Baa3").
        metric_name:     Metric identifier (e.g., "gross").
        start_year:      First year in the calculation (inclusive).
        end_year:        Last year in the calculation (inclusive).

    Returns:
        The average exposure in millions of USD, or ``None`` if no data.
    """

    return average_exposure(rating_category, metric_name, start_year, end_year)


@_make_tool
def top_categories_by_exposure_tool(year: int, metric_name: str, top_n: int = 3) -> List[Tuple[str, float]]:
    """Return the highest-exposure rating buckets for a given year/metric.

    Args:
        year:        Fiscal year of interest (e.g., 2019).
        metric_name: Metric identifier (e.g., "avg").
        top_n:       How many categories to return (default: 3).

    Returns:
        A list of ``(rating_category, exposure_value)`` tuples ordered by
        descending exposure.
    """

    return top_categories_by_exposure(year, metric_name, top_n)


###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_available_years_tool,
    list_rating_categories_tool,
    list_exposure_metrics_tool,
    get_exposure_value_tool,
    compute_ratio_tool,
    convert_millions_to_billions_tool,
    average_exposure_tool,
    top_categories_by_exposure_tool,
]
