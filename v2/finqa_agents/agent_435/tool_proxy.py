from __future__ import annotations

"""tool_proxy.py – glue-layer that exposes our domain helpers to *smolagents*
-----------------------------------------------------------------------------
The evaluation harness (agent_runner.py) expects this module to define a
variable ``TOOLS`` containing a list of **callables** that have already been
wrapped with ``@smolagents.tools.tool`` so that *smolagents* can discover their
signatures and docstrings automatically.

We therefore import the low-level Python helpers from *tools_augmented.py*,
wrap each of them, and then aggregate the wrappers in ``TOOLS``.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_repurchase_programs,
    get_transactions_for_program,
    calculate_cash_for_transactions,
    dollars_to_millions,
    # -------- decoys / noise -------------------------------------------
    get_warrant_exercises_between,
    get_program_remaining_authorization,
)

###############################################################################
# Primary, actually-useful tools                                              #
###############################################################################


@_make_tool
def find_repurchase_programs_tool(start_announcement: str, end_announcement: str) -> List[Dict]:
    """Retrieve share-repurchase programmes announced within a date window.

    Args:
        start_announcement: Inclusive *lower* bound for the announcement date
            (accepts ISO ``YYYY-MM-DD`` or U.S. ``MM/DD/YY`` format).
        end_announcement: Inclusive *upper* bound for the announcement date
            (same accepted formats as *start_announcement*).

    Returns:
        A list of dictionaries, each containing at least the keys
        ``program_id``, ``announcement_date``, ``authorization_amount_mm`` and
        ``description``.
    """

    return find_repurchase_programs(start_announcement, end_announcement)


@_make_tool
def get_transactions_for_program_tool(program_id: int, start_date: str, end_date: str) -> List[Dict]:
    """Return the individual share-repurchase transactions for a programme.

    Args:
        program_id: Identifier of the repurchase programme obtained from
            :pyfunc:`find_repurchase_programs_tool`.
        start_date: Inclusive lower bound for transaction ``trade_date``.
        end_date: Inclusive upper bound for transaction ``trade_date``.

    Returns:
        A list where each element is a dictionary with the keys
        ``trade_date``, ``shares_purchased`` and ``price_per_share``.
    """

    return get_transactions_for_program(program_id, start_date, end_date)


@_make_tool
def calculate_cash_for_transactions_tool(txns: List[Dict]) -> float:
    """Aggregate a list of transaction dicts into total cash outlay.

    Args:
        txns: A list produced by :pyfunc:`get_transactions_for_program_tool`.
            Each dict must contain ``shares_purchased`` and ``price_per_share``.

    Returns:
        Total cash consideration (plain USD) for the provided transactions.
    """

    return calculate_cash_for_transactions(txns)


@_make_tool
def dollars_to_millions_tool(amount_dollars: float, ndigits: int = 1) -> float:
    """Convert a dollar amount to millions.

    Args:
        amount_dollars: The amount expressed in plain U.S. dollars.
        ndigits: Number of decimal places to retain (default **1**).

    Returns:
        *amount_dollars* expressed in millions, rounded to *ndigits* decimal
        places (e.g., ``23.0``).
    """

    return dollars_to_millions(amount_dollars, ndigits)

###############################################################################
# Supplementary / decoy tools (not needed for the optimal reasoning path)     #
###############################################################################


@_make_tool
def get_warrant_exercises_between_tool(start_date: str, end_date: str) -> List[Dict]:
    """Return warrant-exercise events executed within a date range.

    Args:
        start_date: Inclusive lower bound of the search window.
        end_date: Inclusive upper bound of the search window.

    Returns:
        A list of dictionaries; each contains ``exercise_date``,
        ``shares_issued`` and ``cash_received``.  This information is *not*
        required for answering the November-2005 repurchase-cash question and
        serves merely as a distractor.
    """

    return get_warrant_exercises_between(start_date, end_date)


@_make_tool
def get_program_remaining_authorization_tool(program_id: int) -> float:
    """Return the remaining authorisation (in millions) for a programme.

    Args:
        program_id: Identifier of a share-repurchase programme.

    Returns:
        The unused portion of the programme's authorisation capacity, expressed
        in millions of U.S. dollars.  This is a *decoy* for the current task.
    """

    return get_program_remaining_authorization(program_id)

###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    find_repurchase_programs_tool,
    get_transactions_for_program_tool,
    calculate_cash_for_transactions_tool,
    dollars_to_millions_tool,
    # ---- decoys ----------------------------------------------------------
    get_warrant_exercises_between_tool,
    get_program_remaining_authorization_tool,
]
