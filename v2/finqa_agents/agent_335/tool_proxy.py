from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in *tools_augmented.py* as **smolagents**
compatible tools so that they can be consumed by ``agent_runner.py``.

Every wrapped function contains a Google-style docstring so that the
``smolagents.tools.tool`` decorator can automatically derive a JSON schema for
the tool’s signature.
"""

from typing import List, Dict, Union

from tools_augmented import (
    get_downgrade_level_id,
    list_rating_agencies,
    get_rating_agency_id,
    get_collateral_payment_amount,
    get_collateral_payment_amounts_across_agencies,
    calculate_difference,
    compute_average,
    # --- Distractors ------------------------------------------------------
    get_cash_flow_metric,
    list_cash_flow_metrics,
    get_daily_liquidity_buffer,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core, highly-relevant tools
###############################################################################


@_make_tool
def list_rating_agencies_tool() -> List[str]:
    """Return the names of all rating agencies contained in the database.

    Returns:
        A list of agency names, e.g. ``["Moody's", "S&P", "Fitch"]``.
    """

    return list_rating_agencies()


@_make_tool
def get_downgrade_level_id_tool(level_name: str) -> int:
    """Map a downgrade-level *name* to its integer identifier.

    Args:
        level_name: Human-readable downgrade descriptor such as ``"one"`` or
            ``"two"``.

    Returns:
        The corresponding numeric ``level_id``.
    """

    return get_downgrade_level_id(level_name)


@_make_tool
def get_rating_agency_id_tool(agency_name: str) -> int:
    """Return the integer *agency_id* associated with a rating-agency name.

    Args:
        agency_name: Name of the rating agency – for example ``"Moody's"``.

    Returns:
        The numeric ``agency_id``.
    """

    return get_rating_agency_id(agency_name)


@_make_tool
def get_collateral_payment_amount_tool(year: int, level_name: str, agency_name: str) -> int:
    """Look up the collateral / termination-payment requirement.

    Args:
        year: Fiscal year (four digits), e.g. ``2013``.
        level_name: Downgrade severity name – ``"one"``, ``"two"``, etc.
        agency_name: Rating-agency name such as ``"S&P"``.

    Returns:
        Amount expressed in *millions* of USD.
    """

    return get_collateral_payment_amount(year, level_name, agency_name)


@_make_tool
def get_collateral_payment_amounts_across_agencies_tool(year: int, level_name: str) -> Dict[str, int]:
    """Retrieve collateral-payment amounts for *all* agencies.

    Args:
        year: Fiscal year of interest.
        level_name: Downgrade level (``"one"``, ``"two"`` …).

    Returns:
        Mapping ``{agency_name -> amount_in_millions}``.
    """

    return get_collateral_payment_amounts_across_agencies(year, level_name)


@_make_tool
def calculate_difference_tool(high_value: Union[int, float], low_value: Union[int, float]) -> Union[int, float]:
    """Subtract one numeric value from another.

    Args:
        high_value: The minuend (usually the larger number).
        low_value: The subtrahend.

    Returns:
        ``high_value - low_value``; the return type matches the input types
        (``int`` or ``float``).
    """

    return calculate_difference(high_value, low_value)


@_make_tool
def compute_average_tool(values: List[Union[int, float]]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        values: A non-empty list of integers or floats.

    Returns:
        The average of the numbers as a float.
    """

    return compute_average(values)

###############################################################################
# Supplementary / distractor tools (not needed for the optimal plan)
###############################################################################


@_make_tool
def get_cash_flow_metric_tool(year: int, metric_name: str) -> float:
    """Fetch a synthetic cash-flow metric stored in the database.

    Args:
        year: Fiscal year for which the metric is requested.
        metric_name: Name of the metric, e.g. ``"net_cash_from_operations"``.

    Returns:
        Metric value in **billions** of USD.
    """

    return get_cash_flow_metric(year, metric_name)


@_make_tool
def list_cash_flow_metrics_tool(year: int) -> List[str]:
    """List the cash-flow metric names available for a given year.

    Args:
        year: Fiscal year of interest.

    Returns:
        A list of metric names.
    """

    return list_cash_flow_metrics(year)


@_make_tool
def get_daily_liquidity_buffer_tool(date_yyyy_mm_dd: str) -> float:
    """Return the synthetic daily liquidity-buffer amount for the given date.

    Args:
        date_yyyy_mm_dd: Calendar date in ISO format (``YYYY-MM-DD``).

    Returns:
        Liquidity buffer size in **billions** of USD.
    """

    return get_daily_liquidity_buffer(date_yyyy_mm_dd)

###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    # Core tools
    list_rating_agencies_tool,
    get_downgrade_level_id_tool,
    get_rating_agency_id_tool,
    get_collateral_payment_amount_tool,
    get_collateral_payment_amounts_across_agencies_tool,
    calculate_difference_tool,
    compute_average_tool,
    # Distractors
    get_cash_flow_metric_tool,
    list_cash_flow_metrics_tool,
    get_daily_liquidity_buffer_tool,
]
