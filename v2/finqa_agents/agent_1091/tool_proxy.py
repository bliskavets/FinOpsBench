from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the exact same set of finance-domain utilities that live in
`tools_augmented.py`, but wrapped with the `@tool` decorator from
HuggingFace’s *smolagents* so that `agent_runner.py` can import a single list
named ``TOOLS``.

Each wrapper function’s docstring fully specifies its parameters – a strict
requirement for *smolagents* to auto-generate JSON schemas for tool calls.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # decorator alias

# ---------------------------------------------------------------------------
# Import the raw, domain-specific logic that directly hits the SQLite DB.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_balance_sheet_items,
    get_balance_sheet_item_id,
    get_fiscal_year_id,
    get_amount_by_ids,
    get_balance,
    calculate_percentage_change,
    format_as_percentage,
    # Distractors (also exposed)
    get_total_debt,
    calculate_debt_to_cash_ratio,
    get_random_financial_quote,
)

###############################################################################
# Core tools (required for the optimal reasoning chain)                       #
###############################################################################

@_make_tool
def list_balance_sheet_items_tool() -> List[str]:
    """Return the snake-cased names of **all** balance-sheet items stored
    in the synthetic finance database.

    Args:
        None
    Returns:
        A list of item names (strings).
    """

    return list_balance_sheet_items()


@_make_tool
def get_balance_sheet_item_id_tool(item_name: str) -> int:
    """Translate a *balance-sheet item* name into its internal numeric id.

    Args:
        item_name: Exact snake-cased name of the line item (e.g.,
            ``"cash_cash_equivalents_and_marketable_securities"``).
    Returns:
        Integer ``item_id`` that uniquely identifies the item in the DB.
    """

    return get_balance_sheet_item_id(item_name)


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Convert a calendar year (e.g., ``2013``) into its surrogate key.

    Args:
        year: Four-digit fiscal year.
    Returns:
        Integer ``year_id`` used as a foreign key in the DB.
    """

    return get_fiscal_year_id(year)


@_make_tool
def get_amount_by_ids_tool(year_id: int, item_id: int) -> float:
    """Return the stored amount (in millions of USD) for a given
    ``(year_id, item_id)`` pair.

    Args:
        year_id: Surrogate key for the fiscal year.
        item_id: Surrogate key for the balance-sheet item.
    Returns:
        Numeric amount expressed in millions of USD.
    """

    return get_amount_by_ids(year_id, item_id)


@_make_tool
def get_balance_tool(item_name: str, year: int) -> float:
    """Convenience wrapper combining id look-ups and value retrieval.

    Args:
        item_name: Snake-cased name of the balance-sheet item.
        year:      Four-digit fiscal year.
    Returns:
        Amount in millions of USD for the requested item and year.
    """

    return get_balance(item_name, year)


@_make_tool
def calculate_percentage_change_tool(current_value: float, previous_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        current_value: More recent figure (numerator).
        previous_value: Prior figure (denominator).
    Returns:
        Percentage change where a negative result indicates a decline.
    """

    return calculate_percentage_change(current_value, previous_value)


@_make_tool
def format_as_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a raw numeric percentage as a human-readable string.

    Args:
        value:     Numeric percentage (e.g., ``-36.58``).
        decimals:  Number of decimal places to include (default **1**).
    Returns:
        String like ``"-36.6%"`` or ``"12.3%"``.
    """

    return format_as_percentage(value, decimals)

###############################################################################
# Supplementary / distraction tools – not necessary for the main question     #
###############################################################################

@_make_tool
def get_total_debt_tool(year: int) -> float:
    """Return the *total debt* balance for a specified fiscal year.

    Args:
        year: Four-digit fiscal year.
    Returns:
        Total debt amount (millions USD).
    """

    return get_total_debt(year)


@_make_tool
def calculate_debt_to_cash_ratio_tool(year: int) -> float:
    """Compute the Total-Debt-to-Cash ratio for the year provided.

    Args:
        year: Four-digit fiscal year.
    Returns:
        Debt-to-cash ratio (unit-less float). Returns ``inf`` if cash is zero.
    """

    return calculate_debt_to_cash_ratio(year)


@_make_tool
def get_random_financial_quote_tool() -> str:
    """Return an inspirational finance-related quote (pure distraction)."""

    return get_random_financial_quote()

# ---------------------------------------------------------------------------
# Public list that `agent_runner.py` expects to import                        
# ---------------------------------------------------------------------------

TOOLS = [
    list_balance_sheet_items_tool,
    get_balance_sheet_item_id_tool,
    get_fiscal_year_id_tool,
    get_amount_by_ids_tool,
    get_balance_tool,
    calculate_percentage_change_tool,
    format_as_percentage_tool,
    # Distractors
    get_total_debt_tool,
    calculate_debt_to_cash_ratio_tool,
    get_random_financial_quote_tool,
]
