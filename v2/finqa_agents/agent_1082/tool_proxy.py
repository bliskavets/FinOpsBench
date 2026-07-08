from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This file adapts the *raw* helper functions exposed in ``tools_augmented.py`` so
that they can be consumed by a Hugging-Face **smolagents** ToolCallingAgent.  We
simply wrap every public helper with the ``@_make_tool`` decorator and then
publish them through the ``TOOLS`` list so that *agent_runner.py* can import and
hand them to the agent.
"""

from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# Upstream – domain helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_available_years,
    get_statement_id,
    list_statement_items,
    get_item_amount,
    compute_growth_rate,
    calculate_average_item,
    convert_millions_to_dollars,
)

# ---------------------------------------------------------------------------
# smolagents decorator – imported under a private alias to avoid name clash
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
# Tool wrappers                                                               #
###############################################################################

@_make_tool
def list_company_names_tool() -> List[str]:
    """Return the legal names of every company present in the SQLite database."""

    return list_company_names()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate *company_name* into its internal numeric ID.

    Args:
        company_name: Exact company name as stored in the DB (case-sensitive).
    Returns:
        The integer ``company_id``.
    """

    return get_company_id(company_name)


@_make_tool
def list_available_years_tool(company_id: int, statement_type: str = "income_statement") -> List[int]:
    """List fiscal years for which *statement_type* exists for *company_id*.

    Args:
        company_id: Internal numeric identifier of the company.
        statement_type: e.g. "income_statement" (default) or "balance_sheet".
    Returns:
        Sorted list of fiscal years available for that statement.
    """

    return list_available_years(company_id, statement_type)


@_make_tool
def get_statement_id_tool(company_id: int, fiscal_year: int, statement_type: str = "income_statement") -> int:
    """Return the unique identifier of a financial statement.

    Args:
        company_id: Internal numeric company ID.
        fiscal_year: Fiscal year (e.g., 2010).
        statement_type: Statement type (default: "income_statement").
    Returns:
        ``statement_id`` – an integer primary key.
    """

    return get_statement_id(company_id, fiscal_year, statement_type)


@_make_tool
def list_statement_items_tool(statement_id: int) -> List[str]:
    """Return all line-item names recorded in the specified statement.

    Args:
        statement_id: Identifier returned by ``get_statement_id``.
    Returns:
        Alphabetically-sorted list of item names.
    """

    return list_statement_items(statement_id)


@_make_tool
def get_item_amount_tool(statement_id: int, item_name: str) -> float:
    """Return the *amount* (in millions USD) of ``item_name`` within ``statement_id``.

    Args:
        statement_id: Financial statement identifier.
        item_name: Name of the desired line-item (e.g., "net_revenue").
    Returns:
        Numeric amount expressed in millions of U.S. dollars.
    """

    return get_item_amount(statement_id, item_name)


@_make_tool
def compute_growth_rate_tool(old_value: float, new_value: float) -> float:
    """Compute percentage growth from *old_value* to *new_value*, rounded to 1 dp.

    Args:
        old_value: Starting numeric value.
        new_value: Ending numeric value.
    Returns:
        Growth rate as a float (e.g., 11.4 representing 11.4%).
    """

    return compute_growth_rate(old_value, new_value)


# ---------------------------------------------------------------------------
# Extra / distraction helpers – not required for the main query but exported
# for completeness because they are part of the original tool set.
# ---------------------------------------------------------------------------

@_make_tool
def calculate_average_item_tool(company_name: str, item_name: str, start_year: int, end_year: int) -> float:
    """Return the average ``item_name`` amount for ``company_name`` over a range.

    Args:
        company_name: Legal company name (case-sensitive).
        item_name: Line-item name (e.g., "ebitda").
        start_year: Inclusive start of the year range (YYYY).
        end_year: Inclusive end of the year range (YYYY).
    Returns:
        Average value (float) in millions of USD.
    """

    return calculate_average_item(company_name, item_name, start_year, end_year)


@_make_tool
def convert_millions_to_dollars_tool(amount_in_millions: float) -> float:
    """Convert an amount expressed in millions of USD to pure dollar units.

    Args:
        amount_in_millions: Numeric value in millions of dollars.
    Returns:
        Equivalent amount in raw dollars.
    """

    return convert_millions_to_dollars(amount_in_millions)

###############################################################################
# Public export – list of *all* tool callables                                #
###############################################################################

TOOLS = [
    list_company_names_tool,
    get_company_id_tool,
    list_available_years_tool,
    get_statement_id_tool,
    list_statement_items_tool,
    get_item_amount_tool,
    compute_growth_rate_tool,
    calculate_average_item_tool,   # optional / noise
    convert_millions_to_dollars_tool,  # optional / noise
]
