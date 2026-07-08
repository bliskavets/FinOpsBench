from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This file re-exports the augmented *financial-analysis* helpers contained in
``tools_augmented.py`` as *smolagents*-compatible tool objects.  The only
purpose of the module is to build the list ``TOOLS`` that the external
``agent_runner.py`` script imports when instantiating a ``ToolCallingAgent``.

Every public helper that might be useful to the agent is wrapped with the
``@tool`` decorator shipped with *smolagents*.  The decorator inspects the
function’s docstring to autogenerate a JSON schema, therefore each argument is
explicitly documented.
"""

from typing import Any, Dict, List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_reporting_periods,
    get_period_date_range,
    get_purchase_types,
    get_total_shares_for_type,
    get_average_price_for_type,
    compute_dollar_value,
    # Distractors – available but *not* required for the optimal plan
    get_total_shares_all_types,
    get_board_authorisations,
    get_fx_rate,
)

###############################################################################
# Core tools                                                                  #
###############################################################################


@_make_tool
def list_reporting_periods_tool() -> List[str]:
    """Return **all** reporting-period labels that exist in the database.

    Args:
        None
    Returns:
        A list of period labels ordered chronologically (e.g. ["10/2/05 to 10/29/05", …]).
    """

    return list_reporting_periods()


@_make_tool
def get_period_date_range_tool(period_label: str) -> Tuple[str, str]:
    """Return the (start_date, end_date) ISO strings for *period_label*.

    Args:
        period_label: Human-readable reporting-period label such as
            "10/2/05 to 10/29/05".
    Returns:
        A tuple ``(start_date_iso, end_date_iso)`` where each component is a
        string in YYYY-MM-DD format.
    """

    return get_period_date_range(period_label)


@_make_tool
def get_purchase_types_tool(period_label: str) -> List[str]:
    """List distinct *purchase_type*s recorded for *period_label*.

    Args:
        period_label: Reporting-period label.
    Returns:
        A list of purchase-type strings (e.g. ["repurchase_program", "employee_withholding"].)
    """

    return get_purchase_types(period_label)


@_make_tool
def get_total_shares_for_type_tool(period_label: str, purchase_type: str) -> int:
    """Return the total shares bought in *period_label* for *purchase_type*.

    Args:
        period_label: Reporting-period label.
        purchase_type: Category of purchase (e.g. "repurchase_program").
    Returns:
        Integer number of shares.
    """

    return get_total_shares_for_type(period_label, purchase_type)


@_make_tool
def get_average_price_for_type_tool(period_label: str, purchase_type: str) -> float:
    """Return the average price paid per share for the given inputs.

    Args:
        period_label: Reporting-period label.
        purchase_type: Purchase category.
    Returns:
        Average price **in USD**.
    """

    return get_average_price_for_type(period_label, purchase_type)


@_make_tool
def compute_dollar_value_tool(shares: int, avg_price: float) -> int:
    """Multiply *shares* × *avg_price* and round to the nearest whole dollar.

    Args:
        shares: Number of shares.
        avg_price: Average price per share (USD).
    Returns:
        Dollar value (integer, whole USD).
    """

    return compute_dollar_value(shares, avg_price)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@_make_tool
def get_total_shares_all_types_tool(period_label: str) -> int:
    """Return aggregate shares across *all* purchase categories for a period.

    Args:
        period_label: Reporting-period label.
    Returns:
        Integer – total shares irrespective of category.  Note that the figure
        may include transactions *not* relevant to every analysis task.
    """

    return get_total_shares_all_types(period_label)


@_make_tool
def get_board_authorisations_tool() -> List[Dict[str, Any]]:
    """Return historical board authorisations for share-repurchase programmes.

    Args:
        None
    Returns:
        A list where each element is ``{"board_date": str, "authorised_usd": int}``.
    """

    return get_board_authorisations()


@_make_tool
def get_fx_rate_tool(date_iso: str, currency: str) -> float:
    """Return the USD exchange rate for *currency* on *date_iso*.

    Args:
        date_iso: Date in the form YYYY-MM-DD.
        currency: ISO currency code (e.g. "EUR", "GBP").
    Returns:
        USD per 1 unit of the specified currency.
    """

    return get_fx_rate(date_iso, currency)

###############################################################################
# Public export                                                               #
###############################################################################

TOOLS = [
    # Primary tools
    list_reporting_periods_tool,
    get_period_date_range_tool,
    get_purchase_types_tool,
    get_total_shares_for_type_tool,
    get_average_price_for_type_tool,
    compute_dollar_value_tool,
    # Extras / distractors
    get_total_shares_all_types_tool,
    get_board_authorisations_tool,
    get_fx_rate_tool,
]