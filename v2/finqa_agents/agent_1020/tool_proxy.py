from __future__ import annotations

"""Proxy module that exposes the domain-specific helpers from
``tools_augmented.py`` as *smolagents*-compatible tools.

The ``agent_runner.py`` script simply imports ``TOOLS`` from this file and
feeds them to a ``ToolCallingAgent``.  Hence, we only need to wrap the raw
Python functions using the ``@tool`` decorator shipped with *smolagents* and
then collect the decorated callables in the correct order.
"""

from typing import List, Tuple, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the low-level domain functions that actually perform the work
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_ids,
    get_fiscal_year_id,
    list_line_items_by_category,
    get_amount_thousands_usd,
    get_company_amount,
    list_liabilities_for_year,
)

###############################################################################
#                             Tool wrappers                                   #
###############################################################################

@_make_tool
def find_company_ids_tool(partial_name: str) -> List[Tuple[int, str]]:  # noqa: D401
    """Return all companies whose name contains *partial_name* (case-insensitive).

    Args:
        partial_name: Sub-string to search for (e.g. ``"tower"``).

    Returns:
        A list of tuples ``(company_id, company_name)`` sorted alphabetically
        by company name.
    """
    return find_company_ids(partial_name)


@_make_tool
def get_fiscal_year_id_tool(company_id: int, year: int) -> int:  # noqa: D401
    """Retrieve the internal identifier for *company_id*'s fiscal *year*.

    Args:
        company_id: Numeric ID obtained from ``find_company_ids``.
        year: Four-digit calendar year (e.g. ``2012``).

    Returns:
        Integer primary-key of the ``fiscal_years`` row.
    """
    return get_fiscal_year_id(company_id, year)


@_make_tool
def list_line_items_by_category_tool(category_name: str) -> List[str]:  # noqa: D401
    """List all disclosure line-items belonging to *category_name*.

    Args:
        category_name: High-level bucket such as ``"Tax Related Assets"``.

    Returns:
        List of line-item names (strings).
    """
    return list_line_items_by_category(category_name)


@_make_tool
def get_amount_thousands_usd_tool(fiscal_year_id: int, line_item_name: str) -> int:  # noqa: D401
    """Return the reported amount (thousands USD) for the given fact.

    Args:
        fiscal_year_id: ID from ``get_fiscal_year_id``.
        line_item_name: Exact disclosure line-item name.

    Returns:
        Amount in *thousands* of U.S. dollars as an integer.
    """
    return get_amount_thousands_usd(fiscal_year_id, line_item_name)


@_make_tool
def get_company_amount_tool(company_name: str, year: int, line_item_name: str) -> int:  # noqa: D401
    """Convenience helper that fetches an amount in one hop.

    Args:
        company_name: Company name (partial or full, case-insensitive).
        year: Calendar year of interest.
        line_item_name: Disclosure line-item to retrieve.

    Returns:
        Amount in thousands of USD.
    """
    return get_company_amount(company_name, year, line_item_name)


@_make_tool
def list_liabilities_for_year_tool(company_name: str, year: int) -> List[Tuple[str, int]]:  # noqa: D401
    """Return (line_item, amount) pairs for all liability items – a decoy tool.

    Args:
        company_name: Company to query.
        year: Calendar year to query.

    Returns:
        List of tuples ``(line_item_name, amount_thousands_usd)``.
    """
    return list_liabilities_for_year(company_name, year)


###############################################################################
#    Public export – the list that agent_runner.py expects to import          #
###############################################################################

TOOLS = [
    find_company_ids_tool,
    get_fiscal_year_id_tool,
    list_line_items_by_category_tool,
    get_amount_thousands_usd_tool,
    get_company_amount_tool,
    list_liabilities_for_year_tool,
]

# Optional: tidy up namespace
__all__ = ["TOOLS"]
