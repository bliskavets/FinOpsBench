from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Glue-layer that re-exports the callables in *tools_augmented.py* as
`smolagents` JSON-schema aware tools so that `agent_runner.py` can import a
single list named ``TOOLS``.

The only purpose of this file is to satisfy the docstring / JSON-schema
requirements enforced by *smolagents*.  No business logic lives here – every
function simply delegates to its counterpart in ``tools_augmented``.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_fiscal_years_with_transactions,
    get_repurchase_transactions,
    calculate_average_price,
    calculate_percentage_change,
    get_program_authorised_amount,  # distraction / not essential
)

###############################################################################
# Wrapped helper functions                                                    #
###############################################################################


@_make_tool
def list_fiscal_years_with_transactions_tool() -> List[int]:
    """Return every fiscal year that contains at least one share-repurchase
    transaction.

    Returns:
        List[int]: Sorted list of fiscal-year integers, e.g. ``[2005, 2006, 2007]``.
    """

    return list_fiscal_years_with_transactions()


@_make_tool
def get_repurchase_transactions_tool(year: int) -> List[Dict]:
    """Fetch granular share-repurchase transactions for a single fiscal year.

    Args:
        year (int): Fiscal year for which the detailed transaction rows should
            be returned (e.g. ``2007``).

    Returns:
        List[dict]: A list where every element is a dictionary containing the
        keys ``txn_id``, ``program_id``, ``shares``, ``cost`` and ``type``.
    """

    return get_repurchase_transactions(year)


@_make_tool
def calculate_average_price_tool(total_cost: float, total_shares: int) -> float:
    """Compute the average price per share.

    Args:
        total_cost (float): Aggregate dollars spent repurchasing shares.
        total_shares (int): Number of shares repurchased corresponding to
            *total_cost*.

    Returns:
        float: ``total_cost / total_shares``.  Raises ``ZeroDivisionError`` if
        *total_shares* is zero.
    """

    return calculate_average_price(total_cost, total_shares)


@_make_tool
def calculate_percentage_change_tool(old_price: float, new_price: float) -> float:
    """Compute the percentage change from *old_price* to *new_price*.

    Args:
        old_price (float): Baseline price.
        new_price (float): Comparison price.

    Returns:
        float: Percentage change expressed as ``(new_price - old_price) / old_price * 100``.
    """

    return calculate_percentage_change(old_price, new_price)


# ---------------------------------------------------------------------------
# Supplemental / distraction tool – not required for the optimal reasoning   #
# chain but included so that the public interface mirrors *tools_augmented*.  #
# ---------------------------------------------------------------------------


@_make_tool
def get_program_authorised_amount_tool(program_id: int) -> float:
    """Return the board-authorised dollar amount for a repurchase programme.

    Args:
        program_id (int): Identifier of the repurchase programme.

    Returns:
        float: Dollar amount authorised for *program_id*.
    """

    return get_program_authorised_amount(program_id)


###############################################################################
# Public export expected by *agent_runner.py*                                 #
###############################################################################

TOOLS = [
    list_fiscal_years_with_transactions_tool,
    get_repurchase_transactions_tool,
    calculate_average_price_tool,
    calculate_percentage_change_tool,
    get_program_authorised_amount_tool,  # decoy
]

__all__ = ["TOOLS"]
