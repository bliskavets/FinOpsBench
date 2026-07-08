from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the domain-specific helper functions contained in
`tools_augmented.py` as *smolagents* tools so that they can be consumed by
`agent_runner.py` (or any other driver script relying on the ``TOOLS`` list).

Each callable from the augmented toolset is wrapped with the
``@smolagents.tools.tool`` decorator, which converts a normal Python function
into an object implementing the *Tool* protocol understood by *smolagents*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_id,
    get_line_item_id,
    get_financial_amount,
    calculate_percentage_change,
    list_company_names,
    list_line_items,
)

###############################################################################
# Wrappers – one per underlying helper function
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal database identifier for *company_name*.

    Args:
        company_name: Exact (case-insensitive) company name, e.g. "CME Group".

    Returns:
        Integer primary-key that uniquely identifies the company in the DB.
    """

    return get_company_id(company_name)


@_make_tool
def get_line_item_id_tool(line_item_name: str) -> int:
    """Return the internal ID for a financial statement line item.

    Args:
        line_item_name: Exact line-item label (case-insensitive).

    Returns:
        Integer identifier of the requested line item.
    """

    return get_line_item_id(line_item_name)


@_make_tool
def get_financial_amount_tool(company_id: int, line_item_id: int, year: int) -> float:
    """Fetch the amount (in millions USD) booked for the given trio.

    Args:
        company_id: Result from ``get_company_id_tool``.
        line_item_id: Result from ``get_line_item_id_tool``.
        year: Fiscal / calendar year of interest.

    Returns:
        Numeric amount expressed in millions of USD.
    """

    return get_financial_amount(company_id, line_item_id, year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Base amount.
        new_value: Comparison amount.

    Returns:
        Percentage change as a float (e.g., 3.2 represents +3.2%).
    """

    return calculate_percentage_change(old_value, new_value)


@_make_tool
def list_company_names_tool() -> List[str]:
    """Return an alphabetically-sorted list of all company names in the DB."""

    return list_company_names()


@_make_tool
def list_line_items_tool() -> List[str]:
    """Return a list of every financial line-item name available in the DB."""

    return list_line_items()


###############################################################################
# Public catalogue expected by agent_runner.py
###############################################################################

TOOLS = [
    get_company_id_tool,
    get_line_item_id_tool,
    get_financial_amount_tool,
    calculate_percentage_change_tool,
    # supplementary / exploratory helpers
    list_company_names_tool,
    list_line_items_tool,
]
