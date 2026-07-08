from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *finance-domain* helpers from ``tools_augmented.py`` as
smolagents-compatible tools.  The agent-runner script simply imports the
``TOOLS`` list and feeds it to a ``ToolCallingAgent`` – therefore every
callable inside that list **must** be decorated with
``@smolagents.tools.tool`` so that smolagents can introspect its
signature and JSON-schema.

The wrappers below follow Google-style docstrings (required by the
smolagents automatic schema builder).
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    list_statement_types,
    list_items_in_statement,
    fetch_item_amount,
    compute_ratio,
    get_average_item_across_years,  # distractor
)

###############################################################################
# Core tool wrappers                                                         #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names stored in the finance database.

    Returns:
        List[str]: Alphabetically-sorted company names.
    """

    return list_companies()


@_make_tool
def list_statement_types_tool(company_name: str, year: int) -> List[str]:
    """List every statement *type* available for a company in a given year.

    Args:
        company_name (str): Exact name of the company (e.g. ``"ACME Rail Corp"``).
        year (int): Fiscal year of interest (e.g. ``2010``).

    Returns:
        List[str]: Available statement types such as ``"cashflow"``.
    """

    return list_statement_types(company_name, year)


@_make_tool
def list_items_in_statement_tool(company_name: str, year: int, statement_type: str) -> List[str]:
    """Return every *item_name* stored inside a specific financial statement.

    Args:
        company_name (str): Target company.
        year (int): Fiscal year.
        statement_type (str): Statement category (e.g. ``"cashflow"``).

    Returns:
        List[str]: Sorted list of item names contained in the statement.
    """

    return list_items_in_statement(company_name, year, statement_type)


@_make_tool
def fetch_item_amount_tool(
    company_name: str,
    year: int,
    statement_type: str,
    item_name: str,
    as_unit: str = "raw",
) -> float:
    """Retrieve a numeric *item* amount from the structured database.

    Args:
        company_name (str): Company that owns the statement.
        year (int): Fiscal year.
        statement_type (str): Statement category (e.g. ``"cashflow"``).
        item_name (str): Exact item name (e.g. ``"free_cash_flow"``).
        as_unit (str, optional): Desired unit – one of ``"raw"``, ``"million"`` or
            ``"billion"``. Defaults to ``"raw"``.

    Returns:
        float: Requested amount expressed in the selected unit.
    """

    return fetch_item_amount(company_name, year, statement_type, item_name, as_unit)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute *numerator / denominator* rounded to a given precision.

    Args:
        numerator (float): Value to be divided (top of the fraction).
        denominator (float): Value by which to divide (bottom of the fraction).
        precision (int, optional): Number of decimal places to round to. Default is ``2``.

    Returns:
        float: Rounded ratio.
    """

    return compute_ratio(numerator, denominator, precision)


# ─────────────────────────────────────────────────────────────────────────────
# Distractor tool – not needed for the optimal solution, but included to keep
# parity with the underlying augmented tool-set.
# ─────────────────────────────────────────────────────────────────────────────


@_make_tool
def get_average_item_across_years_tool(
    company_name: str,
    item_name: str,
    as_unit: str = "billion",
) -> float:
    """Return the average *item* amount **across all years** for a company.

    Args:
        company_name (str): Target company.
        item_name (str): Item whose historic average is requested.
        as_unit (str, optional): Desired output unit (``"million"`` or ``"billion"``).
            Defaults to ``"billion"``.

    Returns:
        float: Average value for the requested item expressed in the selected unit.
    """

    return get_average_item_across_years(company_name, item_name, as_unit)


###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_companies_tool,
    list_statement_types_tool,
    list_items_in_statement_tool,
    fetch_item_amount_tool,
    compute_ratio_tool,
    get_average_item_across_years_tool,  # distractor
]
