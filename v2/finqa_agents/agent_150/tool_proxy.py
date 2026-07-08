from __future__ import annotations

"""tool_proxy.py  –  Exposes the domain-specific helper functions as
*smolagents*-compatible tools.

The agent_runner.py script simply imports the list ``TOOLS`` from this file
and passes it to the *smolagents* ``ToolCallingAgent``.  Each wrapper below is
nothing more than a thin shim around the real implementation in
``tools_augmented.py``; its purpose is to add the ``@_make_tool`` decorator
**and** to provide a well-formed Google-style docstring so that
*smolagents* can auto-generate an OpenAI-functions JSON schema.  A missing or
malformed docstring field would cause a ``DocstringParsingException`` at
import-time (as seen in the traceback we are fixing).
"""

from typing import Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_company_id,
    find_account_id,
    get_year_end_balance,
    compute_cash_flow_effect,
    get_account_type,
    total_revenue_for_year,
)

###############################################################################
#                                   Tools                                    #
###############################################################################


@_make_tool
def find_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal identifier for *company_name*.

    Args:
        company_name: Full legal name of the company (case-sensitive).

    Returns:
        The integer ``company_id`` if the company is present in the synthetic
        database, otherwise ``None``.
    """

    return find_company_id(company_name)


@_make_tool
def find_account_id_tool(company_id: int, account_name: str) -> Optional[int]:
    """Return the identifier for *account_name* that belongs to *company_id*.

    Args:
        company_id: Integer ID obtained via :pyfunc:`find_company_id_tool`.
        account_name: Exact account name to look up (e.g. "Money Pool").

    Returns:
        The integer ``account_id`` if found; otherwise ``None``.
    """

    return find_account_id(company_id, account_name)


@_make_tool
def get_year_end_balance_tool(company_id: int, account_id: int, year: int) -> Optional[int]:
    """Fetch the 31-December balance (in thousands USD) for the requested trio.

    Args:
        company_id: The company identifier.
        account_id: The financial-account identifier.
        year: Fiscal year of interest (e.g. 2016).

    Returns:
        A signed integer balance expressed in *thousands* of dollars.  Positive
        values denote receivables/assets; negative values denote
        payables/liabilities.  Returns ``None`` if the record is missing.
    """

    return get_year_end_balance(company_id, account_id, year)


@_make_tool
def compute_cash_flow_effect_tool(old_balance_thousands: int, new_balance_thousands: int) -> int:
    """Translate a change in a working-capital account into its cash-flow impact.

    Args:
        old_balance_thousands: Prior-year balance (in thousands of USD).
        new_balance_thousands: Current-year balance (in thousands of USD).

    Returns:
        The cash-flow impact in thousands of dollars.  A *negative* result
        indicates a **use** of cash, whereas a *positive* result indicates a
        **source** of cash.
    """

    return compute_cash_flow_effect(old_balance_thousands, new_balance_thousands)


# ---------------------------- Supplementary tools ---------------------------

@_make_tool
def get_account_type_tool(account_id: int) -> Optional[str]:
    """Return the classification (ASSET or LIABILITY) for *account_id*.

    Args:
        account_id: Financial-account identifier whose type should be probed.

    Returns:
        The string ``"ASSET"`` or ``"LIABILITY"``.  Returns ``None`` if the
        account ID is unknown.
    """

    return get_account_type(account_id)


@_make_tool
def total_revenue_for_year_tool(company_id: int, fiscal_year: int) -> int:
    """Aggregate quarterly revenue into a full-year figure.

    Args:
        company_id: Identifier of the company whose revenue is requested.
        fiscal_year: The fiscal year to aggregate (e.g. 2015).

    Returns:
        Integer total revenue for the year, expressed in thousands of dollars.
    """

    return total_revenue_for_year(company_id, fiscal_year)

###############################################################################
#                               Registry                                     #
###############################################################################

TOOLS = [
    find_company_id_tool,
    find_account_id_tool,
    get_year_end_balance_tool,
    compute_cash_flow_effect_tool,
    get_account_type_tool,          # distraction / not needed for correct answer
    total_revenue_for_year_tool,    # distraction
]
