from __future__ import annotations

"""Tool-proxy module that re-exports every helper defined in *tools_augmented.py*
through the @_make_tool decorator expected by HuggingFace’s **smolagents**.

agent_runner.py merely imports the symbol `TOOLS` from this file and passes it
into a `ToolCallingAgent`.  For smolagents to auto-derive the JSON schema of a
function, **every argument appearing in the signature must have a description
inside the docstring’s *Args:* block**.  The earlier version was missing such
annotations for some wrappers, causing a `DocstringParsingException`.

This fixed version adds fully-qualified docstrings for every exposed tool.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helpers coming from our augmented synthetic-DB toolset.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_in_range,
    get_year_end_balance,
    convert_amount,
    get_conversion_factor,
    is_year_receivable,
    # ── Distractors / noise – still exposed to the agent for completeness ──
    get_total_transactions_amount,
    get_random_financial_statement_items,
)

###############################################################################
#                           Decorated tool wrappers                           #
###############################################################################


@_make_tool
def list_years_in_range_tool(start_year: int, end_year: int) -> List[int]:
    """Return all fiscal years present in the database within the given bounds.

    Args:
        start_year: The first year of the inclusive range (e.g. 2008).
        end_year:   The last year of the inclusive range (e.g. 2011).

    Returns:
        A list of integer fiscal years sorted in ascending order.
    """
    return list_years_in_range(start_year, end_year)


@_make_tool
def get_year_end_balance_tool(year: int) -> int:
    """Fetch the money-pool *year-end* balance for a specific fiscal year.

    Args:
        year: Fiscal year whose balance you want to retrieve (e.g. 2010).

    Returns:
        The raw balance expressed in **thousands** of USD.
        Positive value  → receivable.  Negative value → payable.
    """
    return get_year_end_balance(year)


@_make_tool
def convert_amount_tool(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert a monetary *amount* from one unit to another.

    Args:
        amount:    Numeric amount to convert.
        from_unit: Source monetary unit – one of "thousand", "million", "billion".
        to_unit:   Target monetary unit – one of "thousand", "million", "billion".

    Returns:
        The converted amount expressed in *to_unit*.
    """
    return convert_amount(amount, from_unit, to_unit)


@_make_tool
def get_conversion_factor_tool(from_unit: str, to_unit: str) -> float:
    """Return the multiplicative factor that converts *from_unit* → *to_unit*.

    Args:
        from_unit: Monetary unit you are converting *from* (e.g. "thousand").
        to_unit:   Monetary unit you are converting *to*   (e.g. "million").

    Returns:
        The numeric factor such that ``amount_in_to_unit = amount_in_from_unit × factor``.
    """
    return get_conversion_factor(from_unit, to_unit)


@_make_tool
def is_year_receivable_tool(year: int) -> bool:
    """Tell whether the specified fiscal year ended with a receivable balance.

    Args:
        year: Fiscal year to inspect (e.g. 2009).

    Returns:
        ``True`` if the stored balance is non-negative, i.e. classified as a receivable.
    """
    return is_year_receivable(year)

###############################################################################
#                    Distractor / non-essential tool wrappers                 #
###############################################################################


@_make_tool
def get_total_transactions_amount_tool(year: int) -> int:
    """Return the net total of *all* money-pool transactions for a given year.

    Args:
        year: Fiscal year whose transactions you wish to aggregate.

    Returns:
        Net transactional amount in **thousands** of USD (may be positive or negative).
    """
    return get_total_transactions_amount(year)


@_make_tool
def get_random_financial_statement_items_tool(year: int, limit: int = 5) -> List[Tuple[str, float]]:
    """Return a random sample of miscellaneous financial-statement items.

    Args:
        year:  Fiscal year whose statements to sample.
        limit: Maximum number of items to return. Defaults to 5.

    Returns:
        A list of tuples ``(item_name, amount)`` – purely distractor information.
    """
    return get_random_financial_statement_items(year, limit)

###############################################################################
#                                Export list                                  #
###############################################################################

TOOLS = [
    list_years_in_range_tool,
    get_year_end_balance_tool,
    convert_amount_tool,
    get_conversion_factor_tool,
    is_year_receivable_tool,
    # Distractors
    get_total_transactions_amount_tool,
    get_random_financial_statement_items_tool,
]
