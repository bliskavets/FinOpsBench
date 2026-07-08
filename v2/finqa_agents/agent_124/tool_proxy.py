from __future__ import annotations

"""tool_proxy.py – Expose the finance-database helpers as *smolagents* tools.

The *smolagents* library automatically converts a Python function’s type hints
and **docstring** into a JSON schema that the LLM can inspect.  For the
conversion to succeed, *every* parameter **must** be documented in an `Args:`
section and the output must be documented in a `Returns:` section.

This file therefore wraps each helper from ``tools_augmented.py`` with
`@_make_tool` **and** supplies a full Google-style docstring so that
`smodagents` can parse it without error.  The wrapped callables are collected
into the ``TOOLS`` list that ``agent_runner.py`` imports.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_companies,
    get_company_id,
    list_statement_years,
    get_statement_id,
    list_line_items,
    get_line_item_amount,
    get_amount_for_company_year,
)

###############################################################################
# 1️⃣  Thin wrappers with well-formed docstrings                               #
###############################################################################


@_make_tool
def search_companies_tool(keyword: str) -> List[str]:
    """Return company names that contain the supplied *keyword*.

    Args:
        keyword: Case-insensitive substring that will be matched against the
            ``company_name`` column in the database.  Surrounding wildcards are
            applied automatically, so passing ``"entergy"`` will also match
            "Entergy Arkansas, Inc.".

    Returns:
        A list of matching company names sorted alphabetically.
    """

    return search_companies(keyword)


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a human-readable company name into its internal ID.

    Args:
        company_name: The *exact* legal name stored in the database, e.g.
            ``"Entergy Arkansas, Inc."``.

    Returns:
        The integer primary-key ``company_id`` for the company.
    """

    return get_company_id(company_name)


@_make_tool
def list_statement_years_tool(
    company_id: int, *, statement_type: str = "income_statement"
) -> List[int]:
    """List fiscal years for which a particular statement exists.

    Args:
        company_id: Numeric identifier obtained from
            ``get_company_id_tool``.
        statement_type: Type of statement to search for. Defaults to
            ``"income_statement"`` but can also be ``"balance_sheet"`` or any
            other statement type present in the database.

    Returns:
        A sorted list of fiscal years (integers).
    """

    return list_statement_years(company_id, statement_type)


@_make_tool
def get_statement_id_tool(
    company_id: int,
    year: int,
    *,
    statement_type: str = "income_statement",
) -> int:
    """Return the primary-key ID for a specific financial statement.

    Args:
        company_id: Numeric identifier of the company.
        year: Fiscal year of the desired statement (e.g., ``2016``).
        statement_type: Statement category (default ``"income_statement"``).

    Returns:
        The integer ``statement_id`` corresponding to the requested row.
    """

    return get_statement_id(company_id, year, statement_type)


@_make_tool
def list_line_items_tool(statement_id: int) -> List[str]:
    """List all line-item names available within a statement.

    Args:
        statement_id: Identifier obtained from ``get_statement_id_tool``.

    Returns:
        A list of line-item names sorted alphabetically.
    """

    return list_line_items(statement_id)


@_make_tool
def get_line_item_amount_tool(statement_id: int, line_item: str) -> float:
    """Retrieve the monetary amount for a particular line-item.

    Args:
        statement_id: Identifier of the statement that contains the metric.
        line_item: Name of the metric/line-item, e.g. ``"net_revenue"``.

    Returns:
        The value stored in the database, expressed in *millions* of USD.
    """

    return get_line_item_amount(statement_id, line_item)


@_make_tool
def get_amount_for_company_year_tool(
    company_name: str,
    year: int,
    line_item: str,
    *,
    statement_type: str = "income_statement",
) -> float:
    """Convenience helper that fetches one figure in a single call.

    Internally performs:
      1. ``company_name`` ➜ ``company_id``
      2. ``company_id + year`` ➜ ``statement_id``
      3. ``statement_id + line_item`` ➜ ``amount``

    Args:
        company_name: Full legal name of the company.
        year: Fiscal year to query (e.g., ``2015``).
        line_item: Financial metric to retrieve (e.g., ``"net_revenue"``).
        statement_type: Type of statement; defaults to ``"income_statement"``.

    Returns:
        The requested amount in millions of USD.
    """

    return get_amount_for_company_year(company_name, year, line_item, statement_type)

###############################################################################
# 2️⃣  Public list consumed by `agent_runner.py`                               #
###############################################################################

TOOLS = [
    search_companies_tool,
    get_company_id_tool,
    list_statement_years_tool,
    get_statement_id_tool,
    list_line_items_tool,
    get_line_item_amount_tool,
    get_amount_for_company_year_tool,
]
