from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Turn the helper functions defined in *tools_augmented.py* into **smolagents**
compatible tools.  Each wrapper is annotated with the `@_make_tool` decorator
and contains a *fully-specified* Google-style docstring so that smolagents can
successfully derive a JSON schema for function calling.

The list `TOOLS` is what *agent_runner.py* imports to wire the tools into the
LLM agent.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_program_id,
    sum_shares_before,
    sum_dollars_before,
    list_repurchase_transaction_ids,
    get_transaction_totals,
    get_authorised_amount,
    list_dividend_history,
)

###############################################################################
# Core tools – required to answer the average share-price question            #
###############################################################################


@_make_tool
def find_program_id_tool(program_name: str) -> Optional[int]:
    """Return the internal identifier for a share-repurchase programme.

    Args:
        program_name: Exact name of the repurchase programme (case sensitive).

    Returns:
        The integer *program_id* if the programme exists, otherwise **None**.
    """

    return find_program_id(program_name)


@_make_tool
def sum_shares_before_tool(program_id: int, end_date: str) -> float:
    """Cumulative shares repurchased up to and including *end_date*.

    Args:
        program_id: Numeric identifier obtained from ``find_program_id``.
        end_date: Inclusive upper bound date in ISO format ``YYYY-MM-DD``.

    Returns:
        Total shares repurchased (in **millions of shares**).
    """

    return sum_shares_before(program_id, end_date=end_date)


@_make_tool
def sum_dollars_before_tool(program_id: int, end_date: str) -> float:
    """Cumulative dollars spent repurchasing shares up to *end_date*.

    Args:
        program_id: Numeric identifier of the repurchase programme.
        end_date: Inclusive upper bound date in ISO format ``YYYY-MM-DD``.

    Returns:
        Total dollars spent (in **millions of USD**).
    """

    return sum_dollars_before(program_id, end_date=end_date)

###############################################################################
# Supplementary / distraction tools – not essential for the optimal solution #
###############################################################################


@_make_tool
def list_repurchase_transaction_ids_tool(program_id: int, end_date: str) -> List[int]:
    """List transaction IDs executed on or before *end_date*.

    Args:
        program_id: Numeric identifier of the repurchase programme.
        end_date: Inclusive upper bound date in ISO ``YYYY-MM-DD`` format.

    Returns:
        Ordered list of integer ``txn_id`` values (may be empty).
    """

    return list_repurchase_transaction_ids(program_id, end_date=end_date)


@_make_tool
def get_transaction_totals_tool(txn_id: int) -> Tuple[float, float]:
    """Return share and dollar totals for a single transaction.

    Args:
        txn_id: Identifier of a transaction obtained from
            ``list_repurchase_transaction_ids``.

    Returns:
        A tuple ``(shares_mil, dollars_mil)`` – both expressed in millions.
    """

    return get_transaction_totals(txn_id)


@_make_tool
def get_authorised_amount_tool(program_name: str) -> Optional[float]:
    """Return the board-authorised dollar limit for a programme.

    Args:
        program_name: Exact name of the repurchase programme.

    Returns:
        Authorised amount in millions of USD, or **None** if not found.
    """

    return get_authorised_amount(program_name)


@_make_tool
def list_dividend_history_tool(start_date: str, end_date: str) -> List[Tuple[str, str, float]]:
    """Retrieve cash-dividend records between two dates (decoy information).

    Args:
        start_date: Start of the interval (ISO ``YYYY-MM-DD``).
        end_date: End of the interval (ISO ``YYYY-MM-DD``).

    Returns:
        A list of tuples ``(record_date, payment_date, dividend_per_share)``.
    """

    return list_dividend_history(start_date, end_date)


# ---------------------------------------------------------------------------
# Public export expected by *agent_runner.py*                                 
# ---------------------------------------------------------------------------

TOOLS = [
    find_program_id_tool,
    sum_shares_before_tool,
    sum_dollars_before_tool,
    list_repurchase_transaction_ids_tool,
    get_transaction_totals_tool,
    get_authorised_amount_tool,
    list_dividend_history_tool,
]
