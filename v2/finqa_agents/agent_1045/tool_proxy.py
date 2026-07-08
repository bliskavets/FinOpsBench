from __future__ import annotations

"""tool_proxy.py

Expose the domain-specific helper functions defined in *tools_augmented.py* as
*smolagents* tools so that user scripts (e.g. ``agent_runner.py``) can import a
single ``TOOLS`` list and build an agent without depending on the original
implementation found in *agent.py*.

Each wrapper adds the ``@_make_tool`` decorator and — critically — provides a
fully-specified NumPy-doc-style docstring so that *smolagents* can derive a
JSON schema for function calling.  Every parameter mentioned in the signature
is documented under an ``Args`` section, and the returned value is described
under ``Returns``.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_available_dividend_forecast_periods,
    get_forecast_id_by_description,
    get_metric_value_for_forecast,
    get_announcement_id_from_forecast,
    get_dividend_details,
    convert_periodic_to_annual,
    get_remaining_share_repurchase_authorization,
)

###############################################################################
# Wrapper functions – one per domain helper
###############################################################################


@_make_tool
def get_available_dividend_forecast_periods_tool() -> List[str]:
    """Return every dividend-forecast period description stored in the DB.

    Examples include ``"next twelve months"`` and ``"fiscal 2018"``.

    Args:
        None
    Returns:
        List[str]: A list of human-readable forecast-period descriptions.
    """

    return get_available_dividend_forecast_periods()


@_make_tool
def get_forecast_id_by_description_tool(period_description: str) -> int:
    """Resolve a dividend-forecast *period description* to its internal ID.

    Args:
        period_description (str): The textual label of the forecast period,
            e.g. ``"next twelve months"``.

    Returns:
        int: The integer ID that uniquely identifies the requested forecast
        period inside the database.
    """

    return get_forecast_id_by_description(period_description)


@_make_tool
def get_metric_value_for_forecast_tool(forecast_id: int, metric: str) -> float:
    """Return the numeric value of *metric* for a given dividend forecast.

    Args:
        forecast_id (int): The internal ID of the dividend forecast obtained
            via ``get_forecast_id_by_description``.
        metric (str): The metric name to fetch — for this task typically
            ``"total_dividends"``.

    Returns:
        float: The metric value **in millions of USD**.
    """

    return get_metric_value_for_forecast(forecast_id, metric)


@_make_tool
def get_announcement_id_from_forecast_tool(forecast_id: int) -> int:
    """Return the dividend-announcement ID on which the forecast is based.

    Args:
        forecast_id (int): Internal ID of the dividend forecast.

    Returns:
        int: The corresponding dividend-announcement ID.
    """

    return get_announcement_id_from_forecast(forecast_id)


@_make_tool
def get_dividend_details_tool(announcement_id: int) -> Tuple[str, float, str]:
    """Fetch details for a specific dividend announcement.

    Args:
        announcement_id (int): Internal ID of the dividend announcement.

    Returns:
        Tuple[str, float, str]: A tuple ``(announcement_date, dividend_per_share,
        frequency)`` where
            • ``announcement_date`` is an ISO date string (yyyy-mm-dd),
            • ``dividend_per_share`` is the cash amount per share (USD),
            • ``frequency`` indicates payment frequency (e.g. ``"quarterly"``).
    """

    return get_dividend_details(announcement_id)


@_make_tool
def convert_periodic_to_annual_tool(dividend_per_share: float, frequency: str) -> float:
    """Convert a per-period dividend into an **annualised** per-share amount.

    Args:
        dividend_per_share (float): The cash dividend paid per share in a single
            period (USD).
        frequency (str): Payment frequency – accepted values are
            ``"quarterly"``, ``"semi-annual"`` or ``"annual"`` (case-insensitive).

    Returns:
        float: Annualised dividend per share in USD.
    """

    return convert_periodic_to_annual(dividend_per_share, frequency)


@_make_tool
def get_remaining_share_repurchase_authorization_tool(as_of_date: str) -> float:
    """Return the remaining share-repurchase authorisation on the given date.

    Args:
        as_of_date (str): ISO-formatted date ``yyyy-mm-dd`` defining the
            observation point.

    Returns:
        float: Remaining authorisation amount in millions of USD.
    """

    return get_remaining_share_repurchase_authorization(as_of_date)


###############################################################################
# Public list imported by `agent_runner.py`
###############################################################################

TOOLS = [
    get_available_dividend_forecast_periods_tool,
    get_forecast_id_by_description_tool,
    get_metric_value_for_forecast_tool,
    get_announcement_id_from_forecast_tool,
    get_dividend_details_tool,
    convert_periodic_to_annual_tool,
    get_remaining_share_repurchase_authorization_tool,  # distractor but exposed
]
