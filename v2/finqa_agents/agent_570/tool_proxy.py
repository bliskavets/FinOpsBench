from __future__ import annotations

"""Tool-proxy module that exposes the *same* augmented finance helpers
as formal smolagents tools so that `agent_runner.py` can import and use them.

Every wrapper is decorated with `@_make_tool`, which lets *smolagents* inspect
its signature & docstring to auto-generate the JSON schema required for
function-calling.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_id_by_name,
    list_income_statement_years,
    get_statement_id,
    get_line_item_amount,
    calculate_difference,
    get_operating_income,
    list_statement_line_items,
)

###############################################################################
#                           Wrapper functions                                 #
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return an alphabetically sorted list of every company in the database.

    Returns:
        List[str]: Company names (A→Z).
    """

    return list_all_companies()


@_make_tool
def get_company_id_by_name_tool(name: str) -> Optional[int]:
    """Resolve the internal numeric identifier for a company.

    Args:
        name (str): Exact company name (case-sensitive).

    Returns:
        Optional[int]: Company ID or ``None`` if not found.
    """

    return get_company_id_by_name(name)


@_make_tool
def list_income_statement_years_tool(company_id: int) -> List[int]:
    """List fiscal years that have an Income Statement for the company.

    Args:
        company_id (int): Identifier returned by
            ``get_company_id_by_name_tool``.

    Returns:
        List[int]: Sorted list of fiscal years.
    """

    return list_income_statement_years(company_id)


@_make_tool
def get_statement_id_tool(
    company_id: int,
    year: int,
    statement_type: str = "Income Statement",
) -> Optional[int]:
    """Fetch the unique ID of a specific financial statement.

    Args:
        company_id (int): Internal company identifier.
        year (int): Fiscal year (e.g. 2010).
        statement_type (str, optional): Statement category; defaults to
            "Income Statement".

    Returns:
        Optional[int]: Statement ID or ``None``.
    """

    return get_statement_id(company_id, year, statement_type)


@_make_tool
def get_line_item_amount_tool(statement_id: int, line_item_name: str) -> Optional[int]:
    """Return the amount (in millions USD) for a given line item.

    Args:
        statement_id (int): ID from ``get_statement_id_tool``.
        line_item_name (str): Exact label (e.g. "Net revenue").

    Returns:
        Optional[int]: Amount in millions or ``None`` if absent.
    """

    return get_line_item_amount(statement_id, line_item_name)


@_make_tool
def calculate_difference_tool(newer_amount: int, older_amount: int) -> int:
    """Compute ``newer_amount − older_amount``.

    Args:
        newer_amount (int): More recent value.
        older_amount (int): Earlier value.

    Returns:
        int: Difference of the two amounts.
    """

    return calculate_difference(newer_amount, older_amount)


# -------------------------- Distraction helpers -----------------------------


@_make_tool
def get_operating_income_tool(statement_id: int) -> Optional[int]:
    """Return *Operating income* (millions) for the statement.

    Args:
        statement_id (int): Financial statement ID.

    Returns:
        Optional[int]: Operating income or ``None`` if missing.
    """

    return get_operating_income(statement_id)


@_make_tool
def list_statement_line_items_tool(statement_id: int) -> List[str]:
    """List all line-item names for the specified statement.

    Args:
        statement_id (int): Financial statement ID.

    Returns:
        List[str]: Alphabetically sorted labels.
    """

    return list_statement_line_items(statement_id)

###############################################################################
#                            Public export                                    #
###############################################################################

TOOLS = [
    list_all_companies_tool,
    get_company_id_by_name_tool,
    list_income_statement_years_tool,
    get_statement_id_tool,
    get_line_item_amount_tool,
    calculate_difference_tool,
    # distraction / optional tools
    get_operating_income_tool,
    list_statement_line_items_tool,
]
