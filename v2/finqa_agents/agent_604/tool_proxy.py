from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers implemented in *tools_augmented.py* as
*smolagents* compatible tools so that `agent_runner.py` can import the list
`TOOLS` and build a `ToolCallingAgent` on top of them.

Each public helper from *tools_augmented.py* is wrapped with the
`@smolagents.tools.tool` decorator (aliased as ``_make_tool``) so that the
agent can discover argument signatures and docstrings automatically.
"""

from typing import Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_quarter_date_range,
    sum_repurchase_shares_in_date_range,
    sum_repurchase_cost_in_date_range,
    compute_average_price_per_share,
    get_legacy_average_price,
    get_program_authorization_amount,
)

###############################################################################
# Wrapper functions – one per underlying helper in *tools_augmented.py*        #
###############################################################################


@_make_tool
def get_quarter_date_range_tool(year: int, quarter: str) -> Tuple[str, str]:
    """Return the first and last calendar date for the specified fiscal quarter.

    Args:
        year: Four-digit calendar year, e.g. ``2008``.
        quarter: Fiscal-quarter label – one of ``"Q1"``, ``"Q2"``, ``"Q3"`` or ``"Q4"``.

    Returns:
        Tuple ``(start_date, end_date)`` where each element is an ISO-8601
        date string ``YYYY-MM-DD``.
    """

    return get_quarter_date_range(year, quarter)


@_make_tool
def sum_repurchase_shares_in_date_range_tool(start_date: str, end_date: str) -> int:
    """Sum the number of shares repurchased between two dates (inclusive).

    Args:
        start_date: Inclusive start date in ISO-8601 format ``YYYY-MM-DD``.
        end_date: Inclusive end date in ISO-8601 format ``YYYY-MM-DD``.

    Returns:
        Total number of shares repurchased (absolute count, **not** in millions).
    """

    return sum_repurchase_shares_in_date_range(start_date, end_date)


@_make_tool
def sum_repurchase_cost_in_date_range_tool(start_date: str, end_date: str) -> float:
    """Sum the total USD cost of repurchases executed between two dates.

    Args:
        start_date: Inclusive start date in ISO-8601 format ``YYYY-MM-DD``.
        end_date: Inclusive end date in ISO-8601 format ``YYYY-MM-DD``.

    Returns:
        Aggregate cost (absolute USD, **not** in millions).
    """

    return sum_repurchase_cost_in_date_range(start_date, end_date)


@_make_tool
def compute_average_price_per_share_tool(total_shares: int, total_cost: float) -> float:
    """Compute the average price paid per share.

    Args:
        total_shares: Absolute number of shares purchased.
        total_cost: Aggregate USD cost corresponding to ``total_shares``.

    Returns:
        Average price per share, rounded to two decimal places.
    """

    return compute_average_price_per_share(total_shares, total_cost)


@_make_tool
def get_legacy_average_price_tool(year: int, quarter: str) -> float:
    """Retrieve the *legacy* average price from a deprecated aggregated table.

    Args:
        year: Four-digit calendar year.
        quarter: Fiscal-quarter label – one of ``"Q1"``, ``"Q2"``, ``"Q3"`` or ``"Q4"``.

    Returns:
        Average price per share from the legacy table (may be inaccurate).
    """

    return get_legacy_average_price(year, quarter)


@_make_tool
def get_program_authorization_amount_tool(program_id: int) -> float:
    """Return the authorised dollar amount for a repurchase programme.

    Args:
        program_id: Integer identifier of the stock-repurchase programme.

    Returns:
        Authorised amount (in millions of USD) for the specified programme.
    """

    return get_program_authorization_amount(program_id)


###############################################################################
# Public list imported by `agent_runner.py`                                    #
###############################################################################

TOOLS = [
    get_quarter_date_range_tool,
    sum_repurchase_shares_in_date_range_tool,
    sum_repurchase_cost_in_date_range_tool,
    compute_average_price_per_share_tool,
    get_legacy_average_price_tool,
    get_program_authorization_amount_tool,
]