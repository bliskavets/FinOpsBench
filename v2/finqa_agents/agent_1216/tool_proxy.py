from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *exact* same, smolagents-compatible tool wrappers that are defined
in the synthetic environment.  The agent_runner.py script imports the
``TOOLS`` list from this module so that it can construct a ``ToolCallingAgent``
without knowing any of the internal implementation details.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-exported domain helpers (the *real* logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id_by_name,
    list_fiscal_years,
    get_fiscal_year_id,
    list_tax_reconciliation_categories,
    get_tax_reconciliation_header_id,
    list_reconciliation_line_labels,
    get_line_amount,
    calculate_percentage_change,
    get_currency_rate,  # ← deliberate distractor – still exposed as a tool
)

###############################################################################
#                      smolagents-compatible wrappers                         #
###############################################################################

@_make_tool
def list_company_names_tool() -> List[str]:
    """Return every company name available in the database.

    Returns:
        A list of company names sorted alphabetically.
    """
    return list_company_names()


@_make_tool
def get_company_id_by_name_tool(name: str) -> int:
    """Resolve the internal **company ID** for a given company *name*.

    Args:
        name: Exact company name as stored in the DB (e.g., "Celanese").

    Returns:
        The surrogate primary-key of the requested company.
    """
    return get_company_id_by_name(name)


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the database.

    Returns:
        Ascending list of calendar years.
    """
    return list_fiscal_years()


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Convert a calendar *year* to its internal *fiscal_year* ID.

    Args:
        year: Calendar year (e.g., 2007).

    Returns:
        Surrogate key of the matching fiscal year row.
    """
    return get_fiscal_year_id(year)


@_make_tool
def list_tax_reconciliation_categories_tool(company_id: int, fiscal_year_id: int) -> List[str]:
    """List reconciliation *categories* recorded for a company/year pair.

    Args:
        company_id: Primary-key of the company.
        fiscal_year_id: Primary-key of the fiscal year.

    Returns:
        A list of category strings (e.g., "unrecognized_tax_benefits").
    """
    return list_tax_reconciliation_categories(company_id, fiscal_year_id)


@_make_tool
def get_tax_reconciliation_header_id_tool(company_id: int, fiscal_year_id: int, category: str) -> int:
    """Return the header ID that groups all line items for a reconciliation.

    Args:
        company_id: Primary-key of the company.
        fiscal_year_id: Primary-key of the fiscal year.
        category: Reconciliation category (case-sensitive).

    Returns:
        Primary-key of the reconciliation header row.
    """
    return get_tax_reconciliation_header_id(company_id, fiscal_year_id, category)


@_make_tool
def list_reconciliation_line_labels_tool(header_id: int) -> List[str]:
    """Return the descriptive labels under a reconciliation header.

    Args:
        header_id: Primary-key of the reconciliation header.

    Returns:
        Ordered list of label strings.
    """
    return list_reconciliation_line_labels(header_id)


@_make_tool
def get_line_amount_tool(header_id: int, label_keyword: str) -> float:
    """Return the numeric amount for a specific line item.

    Args:
        header_id: Primary-key of the reconciliation header.
        label_keyword: Beginning of the label to match (case-insensitive).

    Returns:
        Monetary amount stored for the first matching line item.
    """
    return get_line_amount(header_id, label_keyword)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        start_value: Opening value.
        end_value: Closing value.

    Returns:
        Percentage change, i.e. ``((end − start) / start) × 100``.
    """
    return calculate_percentage_change(start_value, end_value)


# --------------------------- Distractor tool --------------------------------
@_make_tool
def get_currency_rate_tool(currency_code: str, year: int) -> float:
    """Return the FX *rate_to_usd* for *currency_code* in a given *year*.

    Note: This tool is **not required** to solve the target question but is
    provided to match the full tool set available in the environment.

    Args:
        currency_code: Three-letter ISO currency code (e.g., "EUR").
        year: Calendar year.

    Returns:
        FX rate to USD stored in the synthetic DB.
    """
    return get_currency_rate(currency_code, year)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_company_names_tool,
    get_company_id_by_name_tool,
    list_fiscal_years_tool,
    get_fiscal_year_id_tool,
    list_tax_reconciliation_categories_tool,
    get_tax_reconciliation_header_id_tool,
    list_reconciliation_line_labels_tool,
    get_line_amount_tool,
    calculate_percentage_change_tool,
    get_currency_rate_tool,  # distractor, still exposed
]
