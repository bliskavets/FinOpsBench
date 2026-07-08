from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the tools implemented in *tools_augmented.py* so that they can be
consumed by HuggingFace's ``smolagents`` library.  Each helper is wrapped with
``@_make_tool`` which turns a plain Python callable into a *smolagents* ``Tool``
object.  The list ``TOOLS`` is what ``agent_runner.py`` imports and passes to
its ``ToolCallingAgent``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_calendar_years,
    list_option_types_for_year,
    fetch_metric,
    get_weighted_avg_price,
    get_total_shares,
    compute_average,
    get_intrinsic_value,
    list_metric_names,
)

###############################################################################
# Primary tools – required for solving the target question                    #
###############################################################################


@_make_tool
def list_calendar_years_tool() -> List[int]:
    """Return every calendar year stored in the SQLite database.

    Returns:
        A list containing the calendar years in ascending order, e.g.
        ``[2004, 2005, 2006, ...]``.
    """

    return list_calendar_years()


@_make_tool
def list_option_types_for_year_tool(year: int) -> List[str]:
    """List the distinct *option categories* that exist for a calendar year.

    Args:
        year: The calendar year for which available option categories
              should be returned (for example ``2006``).

    Returns:
        A list such as ``["exercisable", "outstanding"]``.
    """

    return list_option_types_for_year(year)


@_make_tool
def fetch_metric_tool(year: int, option_type: str, metric_name: str) -> float:
    """Fetch a numeric metric for a specific *(year, option_type, metric_name)*.

    Args:
        year:          Calendar year of interest (e.g. ``2005``).
        option_type:   Option category such as ``"exercisable"`` or
                        ``"outstanding"``.
        metric_name:   The metric identifier – for example
                       ``"weighted_avg_price"`` or ``"shares"``.

    Returns:
        The requested metric value as a ``float``.
    """

    return fetch_metric(year, option_type, metric_name)


@_make_tool
def get_weighted_avg_price_tool(year: int, option_type: str = "exercisable") -> float:
    """Return the *weighted-average exercise price* for a given year.

    Args:
        year:        Calendar year to query (e.g. ``2006``).
        option_type: Option category.  Defaults to ``"exercisable"`` because
                      the assessment focuses on exercisable options.

    Returns:
        The weighted-average exercise price expressed in U.S. dollars.
    """

    return get_weighted_avg_price(year, option_type)


@_make_tool
def get_total_shares_tool(year: int, option_type: str = "exercisable") -> int:
    """Return the number of option shares for a given year/category.

    Args:
        year:        Calendar year to query (e.g. ``2005``).
        option_type: Option category.  Defaults to ``"exercisable"``.

    Returns:
        The total number of option shares as an ``int``.
    """

    return get_total_shares(year, option_type)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of *values* rounded to two decimals.

    Args:
        values: A list of numeric observations (``float`` / ``int``).

    Returns:
        The average of the supplied numbers, rounded to **two** decimal places.
    """

    return compute_average(values)

###############################################################################
# Supplementary / distractor tools – not needed for the optimal solution      #
###############################################################################


@_make_tool
def get_intrinsic_value_tool(year: int, option_type: str = "exercisable") -> float:
    """Return the *intrinsic value* metric for completeness (distractor).

    Args:
        year:        Calendar year to query.
        option_type: Option category. Defaults to ``"exercisable"``.

    Returns:
        The intrinsic value as a ``float``.
    """

    return get_intrinsic_value(year, option_type)


@_make_tool
def list_metric_names_tool(year: int, option_type: str) -> List[str]:
    """List every metric name recorded for a *(year, option_type)* pair.

    Args:
        year:        Calendar year to inspect.
        option_type: Option category string, e.g. ``"exercisable"``.

    Returns:
        A list such as ``["intrinsic_value", "shares", "weighted_avg_price"]``.
    """

    return list_metric_names(year, option_type)

###############################################################################
# Public export – the list imported by *agent_runner.py*                      #
###############################################################################

TOOLS = [
    list_calendar_years_tool,
    list_option_types_for_year_tool,
    fetch_metric_tool,
    get_weighted_avg_price_tool,
    get_total_shares_tool,
    compute_average_tool,
    get_intrinsic_value_tool,  # distractor
    list_metric_names_tool,    # distractor
]