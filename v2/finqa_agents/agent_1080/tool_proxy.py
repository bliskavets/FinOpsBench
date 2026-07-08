from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the database-query helpers contained in *tools_augmented.py* as
*smolagents*-compatible tools so that ``agent_runner.py`` can import the
``TOOLS`` list and pass it to a ``ToolCallingAgent``.

Every public helper in *tools_augmented.py* is wrapped with the
``@_make_tool`` decorator that ships with *smolagents*.  The wrappers do not
add any logic – they merely forward the positional/keyword arguments so that
schema generation works correctly.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_reporting_periods,
    get_summary_for_period,
    list_event_dates,
    list_brands_with_impairment_on_date,
    get_impairment_for_brand_on_date,
    aggregate_impairment_on_date,
    get_latest_impairment_for_brand,
)

###############################################################################
#                      Wrappers around the underlying helpers                #
###############################################################################


@_make_tool
def list_reporting_periods_tool() -> List[str]:
    """Return every distinct reporting period label present in the database.

    Args:
        None
    Returns:
        List[str]: Period labels such as ``["Q2-2019", "Q4-2018"]``.
    """

    return list_reporting_periods()


@_make_tool
def get_summary_for_period_tool(period: str) -> Dict[str, float]:
    """Return the consolidated impairment summary for *period*.

    Args:
        period (str): Reporting-period label, e.g. ``"Q2-2019"``.
    Returns:
        Dict[str, float]: ``{"total_impairment": 192.6}`` for a known period;
        an empty dict if the period is unknown.
    """

    return get_summary_for_period(period)


@_make_tool
def list_event_dates_tool() -> List[str]:
    """List ISO-8601 dates that have *positive* impairment events.

    Args:
        None
    Returns:
        List[str]: Chronologically sorted dates such as ``["2018-11-25"]``.
    """

    return list_event_dates()


@_make_tool
def list_brands_with_impairment_on_date_tool(event_date: str) -> List[str]:
    """Return brands that recorded impairments on *event_date*.

    Args:
        event_date (str): Date in ``YYYY-MM-DD`` format.
    Returns:
        List[str]: Brand names (case preserved) with positive impairment.
    """

    return list_brands_with_impairment_on_date(event_date)


@_make_tool
def get_impairment_for_brand_on_date_tool(brand: str, event_date: str) -> float:
    """Return the impairment charge for *brand* on *event_date*.

    Args:
        brand (str): Brand name (case-insensitive).
        event_date (str): ``YYYY-MM-DD`` date string.
    Returns:
        float: Impairment amount in millions of USD (``0.0`` if none).
    """

    return get_impairment_for_brand_on_date(brand, event_date)


@_make_tool
def aggregate_impairment_on_date_tool(event_date: str) -> float:
    """Sum all impairment charges that occurred on *event_date*.

    Args:
        event_date (str): Date in ``YYYY-MM-DD`` format.
    Returns:
        float: Total impairment for that date in millions of USD.
    """

    return aggregate_impairment_on_date(event_date)


@_make_tool
def get_latest_impairment_for_brand_tool(brand: str) -> float:
    """Return the most recent impairment charge for *brand* (may be zero).

    Args:
        brand (str): Brand name (case-insensitive).
    Returns:
        float: Latest impairment amount in millions of USD.
    """

    return get_latest_impairment_for_brand(brand)


###############################################################################
# Public export expected by *agent_runner.py*                                 #
###############################################################################

TOOLS = [
    list_reporting_periods_tool,
    get_summary_for_period_tool,
    list_event_dates_tool,
    list_brands_with_impairment_on_date_tool,
    get_impairment_for_brand_on_date_tool,
    aggregate_impairment_on_date_tool,
    get_latest_impairment_for_brand_tool,
]
