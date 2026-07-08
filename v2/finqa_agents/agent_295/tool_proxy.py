from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helpers in ``tools_augmented.py`` as *smolagents*-compatible
function-calling tools.  The list ``TOOLS`` is imported by *agent_runner.py*.
Every doc-string **must** describe *all* parameters so that *smolagents* can
build a JSON schema for the OpenAI function-calling interface.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_year_key,
    get_metric_key,
    get_yearly_metric_amount_thousand,
    convert_thousand_to_million,
    calculate_difference,
    format_percentage,
    # Decoys / distraction tools
    sum_quarterly_metric_amount_thousand,
    get_exchange_rate_to_usd,
)

################################################################################
# Core tools – required to compute the correct answer
################################################################################

@_make_tool
def get_year_key_tool(year: int) -> int:  # noqa: D401
    """Return the internal database *surrogate key* for a fiscal year.

    Args:
        year: Fiscal year of interest (e.g. ``2013``).

    Returns:
        Integer primary-key used in the DB schema for that year.
    """
    return get_year_key(year)


@_make_tool
def get_metric_key_tool(metric_name: str) -> int:  # noqa: D401
    """Return the internal database key for a metric name.

    Args:
        metric_name: Exact name of the metric (e.g. ``"free_cash_flow"``).

    Returns:
        Integer primary-key identifying *metric_name* in the DB.
    """
    return get_metric_key(metric_name)


@_make_tool
def get_yearly_metric_amount_thousand_tool(year: int, metric_name: str) -> float:  # noqa: D401
    """Fetch a yearly metric amount stored in **thousands** of USD.

    Args:
        year: Fiscal year (e.g. ``2013``).
        metric_name: Metric to retrieve (e.g. ``"cash_provided_by_operating_activities"``).

    Returns:
        Amount expressed in *thousands* of USD.
    """
    return get_yearly_metric_amount_thousand(year, metric_name)


@_make_tool
def convert_thousand_to_million_tool(amount_thousand: float) -> float:  # noqa: D401
    """Convert a monetary value from thousands ➜ millions of USD.

    Args:
        amount_thousand: Monetary amount expressed in *thousands* of USD.

    Returns:
        Same monetary amount expressed in *millions* of USD.
    """
    return convert_thousand_to_million(amount_thousand)


@_make_tool
def calculate_difference_tool(minuend: float, subtrahend: float) -> float:  # noqa: D401
    """Return the arithmetic difference ``minuend − subtrahend``.

    Args:
        minuend: The value from which *subtrahend* will be subtracted.
        subtrahend: The value that will be subtracted from *minuend*.

    Returns:
        Numeric result of the subtraction.
    """
    return calculate_difference(minuend, subtrahend)


@_make_tool
def format_percentage_tool(numerator: float, denominator: float, precision: int = 1) -> str:  # noqa: D401
    """Compute and format `(numerator / denominator) * 100` as a percentage.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction (**must be non-zero**).
        precision: Number of decimal places to include (default ``1``).

    Returns:
        Percentage string rounded to *precision* places with a trailing ``%``.
    """
    return format_percentage(numerator, denominator, precision)

################################################################################
# Decoy / distraction tools – not needed for the optimal solution
################################################################################

@_make_tool
def sum_quarterly_metric_amount_thousand_tool(year: int, metric_name: str) -> float:  # noqa: D401
    """Return the *sum* of quarterly amounts for a metric in a given year.

    Args:
        year: Fiscal year (e.g. ``2013``).
        metric_name: Metric to aggregate.

    Returns:
        Total amount (in thousands USD) across all four quarters.
    """
    return sum_quarterly_metric_amount_thousand(year, metric_name)


@_make_tool
def get_exchange_rate_to_usd_tool(currency_code: str) -> float:  # noqa: D401
    """Return the synthetic exchange rate (USD per one *currency_code* unit).

    Args:
        currency_code: ISO currency code, case-insensitive (e.g. ``"EUR"``).

    Returns:
        Exchange rate expressed as USD per unit of *currency_code*.
    """
    return get_exchange_rate_to_usd(currency_code)

################################################################################
# Aggregate list consumed by agent_runner.py
################################################################################

TOOLS: List = [
    get_year_key_tool,
    get_metric_key_tool,
    get_yearly_metric_amount_thousand_tool,
    convert_thousand_to_million_tool,
    calculate_difference_tool,
    format_percentage_tool,
    # Decoys
    sum_quarterly_metric_amount_thousand_tool,
    get_exchange_rate_to_usd_tool,
]
