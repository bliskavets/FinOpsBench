from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented-database helpers contained in ``tools_augmented.py`` as
*smolagents* compatible tools.  Each wrapper simply forwards the call to the
underlying implementation but is decorated with ``@_make_tool`` so that
*smolagents* can automatically build the JSON schemas required for function
calling.  All docstrings follow the Google-style convention expected by the
library (that is: every *parameter* and the *return value* are explicitly
listed and described).
"""
from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    compute_percentage_change as _compute_percentage_change,
    floor_to_one_decimal as _floor_to_one_decimal,
    get_dividend_yield_percent as _get_dividend_yield_percent,
    get_expected_volatility_ratio as _get_expected_volatility_ratio,
    get_market_closing_price as _get_market_closing_price,
    get_metric_id as _get_metric_id,
    get_option_assumption_value as _get_option_assumption_value,
    get_weighted_average_fair_value as _get_weighted_average_fair_value,
    get_year_id as _get_year_id,
    list_metrics_for_year as _list_metrics_for_year,
    list_years_with_metric as _list_years_with_metric,
)

###############################################################################
# Primary domain tools – required to solve the core task
###############################################################################


@_make_tool
def get_metric_id(metric_name: str) -> int:  # noqa: D401
    """Return the surrogate ``metric_id`` for a given *metric* name.

    Args:
        metric_name (str): Exact textual name of the metric as stored in the
            database (e.g. ``"expected_volatility"``).

    Returns:
        int: Integer primary-key value that uniquely identifies the metric.
    """
    return _get_metric_id(metric_name)


@_make_tool
def get_year_id(year: int) -> int:  # noqa: D401
    """Return the surrogate identifier for a fiscal *year*.

    Args:
        year (int): Calendar year (e.g. ``2008``).

    Returns:
        int: Row identifier of the year inside ``fiscal_years`` table.
    """
    return _get_year_id(year)


@_make_tool
def get_option_assumption_value(year: int, metric_name: str) -> float:  # noqa: D401
    """Generic accessor that retrieves *metric_name* value for *year*.

    Args:
        year (int): Calendar year of interest.
        metric_name (str): Name of the metric, for example
            ``"expected_volatility"``.

    Returns:
        float: Numeric value stored in the database for the given metric/year.
    """
    return _get_option_assumption_value(year, metric_name)


@_make_tool
def get_expected_volatility_ratio(year: int) -> float:  # noqa: D401
    """Return expected stock-price volatility (ratio) for *year*.

    Args:
        year (int): Calendar year.

    Returns:
        float: Volatility expressed as a ratio (e.g. ``0.3845``).
    """
    return _get_expected_volatility_ratio(year)


@_make_tool
def compute_percentage_change(new_value: float, old_value: float) -> float:  # noqa: D401
    """Compute the percentual change from *old_value* to *new_value*.

    Args:
        new_value (float): Metric value for the more recent period.
        old_value (float): Metric value for the earlier period.

    Returns:
        float: Percentual change expressed *in percent* (e.g. ``4.57``).
    """
    return _compute_percentage_change(new_value, old_value)


@_make_tool
def floor_to_one_decimal(value: float) -> str:  # noqa: D401
    """Floor *value* to one decimal place and append a percent sign.

    Args:
        value (float): Percentage value that needs formatting.

    Returns:
        str: Formatted representation such as ``"4.5%"``.
    """
    return _floor_to_one_decimal(value)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def get_dividend_yield_percent(year: int) -> float:  # noqa: D401
    """Return the dividend yield for a fiscal year.

    Args:
        year (int): Calendar year whose dividend yield is requested.

    Returns:
        float: Dividend yield expressed as a percentage (e.g. ``3.75`` for
        3.75 %).
    """
    return _get_dividend_yield_percent(year)


@_make_tool
def get_weighted_average_fair_value(year: int) -> float:  # noqa: D401
    """Return weighted-average fair value of options granted in *year*.

    Args:
        year (int): Calendar year for which the value is requested.

    Returns:
        float: Fair value in USD.
    """
    return _get_weighted_average_fair_value(year)


@_make_tool
def list_metrics_for_year(year: int) -> List[str]:  # noqa: D401
    """List all metric names that have recorded values for *year*.

    Args:
        year (int): Calendar year.

    Returns:
        List[str]: Alphabetically sorted list of metric names.
    """
    return _list_metrics_for_year(year)


@_make_tool
def list_years_with_metric(metric_name: str) -> List[int]:  # noqa: D401
    """Return all fiscal years that contain *metric_name*.

    Args:
        metric_name (str): Name of the metric of interest.

    Returns:
        List[int]: Sorted list of calendar years for which the metric exists.
    """
    return _list_years_with_metric(metric_name)


@_make_tool
def get_market_closing_price(year: int) -> float:  # noqa: D401
    """Return synthetic market closing price for the company in *year*.

    Args:
        year (int): Calendar year.

    Returns:
        float: Closing share price in USD.
    """
    return _get_market_closing_price(year)

###############################################################################
# Collection consumed by ``agent_runner.py``
###############################################################################

TOOLS = [
    get_metric_id,
    get_year_id,
    get_option_assumption_value,
    get_expected_volatility_ratio,
    compute_percentage_change,
    floor_to_one_decimal,
    get_dividend_yield_percent,
    get_weighted_average_fair_value,
    list_metrics_for_year,
    list_years_with_metric,
    get_market_closing_price,
]