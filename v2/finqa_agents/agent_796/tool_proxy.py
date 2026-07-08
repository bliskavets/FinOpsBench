from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions from *tools_augmented.py* as `smolagents` tools.
The *agent_runner.py* script only imports the symbol ``TOOLS`` from this file.

The previous implementation used ``Any`` inside the type annotation of
``sum_transaction_costs_tool`` which caused the JSON schema produced by
`smolagents` to contain the illegal literal ``"any"``.  The OpenAI API
rejected that schema with the error:

    Invalid schema for function 'sum_transaction_costs_tool': 'any' is not
    valid under any of the given schemas.

To fix this we define a *TypedDict* that explicitly specifies the three
fields of a transaction – ``trade_date``, ``shares`` and ``price`` – and use
``List[Transaction]`` as the parameter type.  This gives the schema builder
all the information it needs without relying on the forbidden ``Any`` type.

The runtime behaviour remains unchanged: the wrapper still accepts either
(1) a list of such dicts *or* (2) the original list/tuple ``(date, shares,
price)`` structure and normalises everything before delegating to
``tools_augmented.sum_transaction_costs``.
"""

from typing import List, Tuple, TypedDict, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_repurchase_programs_by_approval_year as _list_programs,
    list_transactions_for_program as _list_txns,
    sum_transaction_costs as _sum_costs,
    dollars_to_millions as _usd_to_musd,
    list_withheld_share_transactions as _list_withheld,
)

###############################################################################
#                           Helper type definitions                           #
###############################################################################

class Transaction(TypedDict):
    trade_date: str  # ISO date string YYYY-MM-DD
    shares: int      # number of shares purchased
    price: float     # price paid per share in USD


###############################################################################
#                               CORE TOOLS                                    #
###############################################################################


@_make_tool
def list_repurchase_programs_by_approval_year_tool(year: int) -> List[Tuple[int, str]]:
    """Return all share-repurchase programmes approved in *year*.

    Args:
        year: Calendar year, e.g. ``2016``.

    Returns:
        A list of ``(program_id, program_name)`` tuples sorted by approval date.
    """

    return _list_programs(year)


@_make_tool
def list_transactions_for_program_tool(
    program_id: int, start_date: str, end_date: str
) -> List[Tuple[str, int, float]]:
    """Return market-repurchase transactions executed under *program_id*.

    Args:
        program_id: Identifier of the repurchase programme.
        start_date: Inclusive ISO start date ``YYYY-MM-DD``.
        end_date:   Inclusive ISO end   date ``YYYY-MM-DD``.

    Returns:
        A list of tuples ``(trade_date, shares, price)`` ordered chronologically.
    """

    return _list_txns(program_id, start_date, end_date)


@_make_tool
def sum_transaction_costs_tool(transactions: List[Transaction]) -> float:  # noqa: D401
    """Aggregate cash paid (USD) for *transactions*.

    Each transaction must supply the keys:
    ``trade_date`` (str), ``shares`` (int) and ``price`` (float).

    The wrapper is tolerant: if a 3-item list/tuple ``(date, shares, price)``
    is supplied instead of a dict, it will still be processed correctly.

    Args:
        transactions: List of transaction objects as described above.

    Returns:
        Total cost in U.S. dollars (*shares × price* summed across transactions).
    """

    # Normalise incoming JSON-serialisable objects into the tuple format that
    # *tools_augmented.sum_transaction_costs* expects.
    normalised: List[Tuple[str, int, float]] = []
    for tx in transactions:  # type: ignore[assignment]
        if isinstance(tx, (list, tuple)) and len(tx) == 3:
            trade_date, shares, price = tx  # type: ignore[misc]
        else:  # assume mapping / dict-like
            trade_date = str(tx["trade_date"])
            shares = int(tx["shares"])
            price = float(tx["price"])
        normalised.append((trade_date, shares, price))

    return _sum_costs(normalised)


@_make_tool
def dollars_to_millions_tool(amount: float) -> float:
    """Convert a USD figure to millions of USD.

    Args:
        amount: Amount in U.S. dollars.

    Returns:
        The same amount expressed in millions of U.S. dollars.
    """

    return _usd_to_musd(amount)


###############################################################################
#                    SUPPLEMENTARY / DISTRACTOR TOOL                          #
###############################################################################


@_make_tool
def list_withheld_share_transactions_tool(
    start_date: str, end_date: str
) -> List[Tuple[str, int, float]]:
    """Return share-withholding (tax) transactions in the date range.

    Args:
        start_date: Inclusive ISO start date ``YYYY-MM-DD``.
        end_date:   Inclusive ISO end   date ``YYYY-MM-DD``.

    Returns:
        A list of tuples ``(txn_date, shares, price)`` ordered by date.
    """

    return _list_withheld(start_date, end_date)


###############################################################################
#                             PUBLIC TOOL LIST                                #
###############################################################################

TOOLS = [
    list_repurchase_programs_by_approval_year_tool,
    list_transactions_for_program_tool,
    sum_transaction_costs_tool,
    dollars_to_millions_tool,
    list_withheld_share_transactions_tool,  # optional / decoy
]

__all__ = ["TOOLS"]