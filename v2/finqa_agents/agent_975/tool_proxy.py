from __future__ import annotations

"""tool_proxy.py
------------------------------------------------
Expose the domain-specific functions found in *tools_augmented.py* as
smolagents-compatible tools.  The agent_runner.py script imports the
`TOOLS` variable defined here and feeds it to the `ToolCallingAgent`.
Each wrapper is annotated with `@_make_tool`, which converts the plain
Python callable into an object that smolagents can invoke via the LLM’s
function-calling interface.
"""

from typing import List, Dict, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic functions (not decorated).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_share_programs,
    get_program_global_limit,
    get_periods_for_program,
    list_available_periods,
    get_transaction_details,
    list_dividend_declarations,
    get_stock_split_ratio,
)

###############################################################################
# Wrapper functions – one per public utility in tools_augmented.py
###############################################################################

@_make_tool
def list_share_programs_tool() -> List[str]:
    """Return the names of all board-authorised share-repurchase programmes.

    Example return value:
        ["2018 Share Repurchase Authorisation"]
    """

    return list_share_programs()


@_make_tool
def get_program_global_limit_tool(program_name: str) -> float:
    """Return the USD notional ceiling authorised for *program_name*.

    Args:
        program_name: Exact programme name as returned by
            ``list_share_programs_tool``.
    Returns:
        The global limit in plain US dollars (float).
    """

    return get_program_global_limit(program_name)


@_make_tool
def get_periods_for_program_tool(program_name: str) -> List[str]:
    """List every accounting period associated with *program_name*.

    Args:
        program_name: Programme name from ``list_share_programs_tool``.
    Returns:
        Ordered list of period labels – e.g. ["October 2018", "November 2018"].
    """

    return get_periods_for_program(program_name)


@_make_tool
def list_available_periods_tool() -> List[str]:
    """Return all period labels across *every* share-repurchase programme."""

    return list_available_periods()


@_make_tool
def get_transaction_details_tool(period_label: str) -> List[Dict[str, float]]:
    """Return granular repurchase transactions executed in *period_label*.

    Args:
        period_label: A string such as "October 2018".
    Returns:
        A list of dicts, each containing::
            {
                "shares": <int>,
                "price_per_share": <float>
            }
    """

    return get_transaction_details(period_label)


# ----------------------------- Distraction tools -----------------------------

@_make_tool
def list_dividend_declarations_tool() -> List[Tuple[str, float]]:
    """Return historical cash-dividend declarations.

    Each tuple is (declaration_date, amount_per_share).
    """

    return list_dividend_declarations()


@_make_tool
def get_stock_split_ratio_tool(split_date: str) -> float:
    """Return the stock-split ratio that became effective on *split_date*.

    Args:
        split_date: Date string in ISO format (YYYY-MM-DD).
    Returns:
        The ratio as a float (e.g., 2.0 for a 2-for-1 split).
    """

    return get_stock_split_ratio(split_date)

###############################################################################
# Public export consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_share_programs_tool,
    get_program_global_limit_tool,
    get_periods_for_program_tool,
    list_available_periods_tool,
    get_transaction_details_tool,
    # Distraction utilities
    list_dividend_declarations_tool,
    get_stock_split_ratio_tool,
]
