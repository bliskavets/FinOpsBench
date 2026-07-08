from __future__ import annotations

"""tool_proxy.py – smolagents–compatible wrappers around tools_augmented
-----------------------------------------------------------------------
This file exposes the **exact** same helper functions as *tools_augmented.py*
(but wrapped with the ``@_make_tool`` decorator) so that HuggingFace’s
*smolagents* runtime can discover their signatures and invoke them through
structured tool-calling.

The wrappers are deliberately thin – they just forward the call to the real
implementation – yet every function comes with a fully-fledged docstring so
that *smolagents* can auto-generate the JSON schema that OpenAI’s
function-calling interface requires.
"""

from typing import List, Optional, Union

# ---------------------------------------------------------------------------
#  3rd-party – smolagents
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
#  Project-internal – real implementations that talk to SQLite
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_statements as _list_statements_impl,
    list_line_items as _list_line_items_impl,
    get_amount as _get_amount_impl,
    calculate_percentage as _calculate_percentage_impl,
    list_recurring_operating_expenses as _list_recurring_operating_expenses_impl,
    get_random_financial_quote as _get_random_financial_quote_impl,
)

###############################################################################
#                                TOOL WRAPPERS                                #
###############################################################################

@_make_tool
def list_statements() -> List[str]:
    """Return the names of *all* financial statements present in the database.

    Returns:
        A list of statement names (sorted alphabetically).
    """
    return _list_statements_impl()


@_make_tool
def list_line_items(statement_name: str, recurring_only: Optional[bool] = None) -> List[str]:
    """Return the line-item names that belong to *statement_name*.

    Args:
        statement_name: The exact statement name as provided by
            :pyfunc:`list_statements` (case sensitive).
        recurring_only: Set to **True** to restrict results to *recurring*
            entries, **False** for *non-recurring* entries, or **None** (the
            default) to obtain both kinds.

    Returns:
        A list of line-item names occurring in the selected statement.
    """
    return _list_line_items_impl(statement_name, recurring_only)


@_make_tool
def get_amount(
    year: int,
    statement_name: str,
    line_item_name: str,
    recurring: Optional[bool] = None,
) -> Optional[Union[int, float]]:
    """Fetch the absolute *amount* (millions USD) for a specific record.

    Args:
        year: Fiscal year (e.g. ``2008``).
        statement_name: A statement returned by :pyfunc:`list_statements`.
        line_item_name: One of the items obtained via :pyfunc:`list_line_items`.
        recurring: **True** → look only at *recurring* values; **False** → only
            *non-recurring* values; **None** (default) → prefer the
            non-recurring entry and fall back to recurring if necessary.

    Returns:
        The requested numeric amount or *None* if no matching record exists.
    """
    return _get_amount_impl(year, statement_name, line_item_name, recurring=recurring)


@_make_tool
def calculate_percentage(numerator: float, denominator: float, decimals: int = 2) -> str:
    """Compute ``numerator / denominator`` as a percentage string, rounded up.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction.
        decimals: Number of decimal places to show (default **2**).

    Returns:
        A percentage string such as ``"12.34%"`` using *ceiling* rounding.
    """
    return _calculate_percentage_impl(numerator, denominator, decimals=decimals)


# ------------------------------  Optional tools  -----------------------------

@_make_tool
def list_recurring_operating_expenses(year: int) -> List[str]:
    """Return recurring operating-expense type line-items for the given year.

    Args:
        year: Fiscal year to inspect (e.g. ``2009``).

    Returns:
        A sorted list of line-item names that qualify as recurring operating
        expenses recorded in the specified year.
    """
    return _list_recurring_operating_expenses_impl(year)


@_make_tool
def get_random_financial_quote() -> str:
    """Return a random motivational finance quote.  Pure eye-candy."""
    return _get_random_financial_quote_impl()


###############################################################################
#                               TOOLS REGISTRY                                #
###############################################################################

TOOLS = [
    list_statements,
    list_line_items,
    get_amount,
    calculate_percentage,
    list_recurring_operating_expenses,
    get_random_financial_quote,
]
