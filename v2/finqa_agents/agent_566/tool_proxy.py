from __future__ import annotations

"""smolagents tool-proxy for the *augmented Entergy* synthetic environment.

This module exposes a list named ``TOOLS`` that agent_runner.py imports.  Each
entry is a callable produced via the ``@tool`` decorator from *smolagents* and
wraps a domain-specific helper from ``tools_augmented.py``.

Important:  *smolagents* inspects the docstrings of the wrapped functions to
build a JSON schema.  Every parameter therefore **must** have an accompanying
`Args:` entry and every function must document its `Returns:` value.  Omitting
these sections causes a ``DocstringParsingException`` at import-time.
"""

from typing import Any, Dict, List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic helpers (no raw SQL exposed)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_payment_categories,
    get_category_code,
    list_operating_companies,
    get_company_payments,
    get_company_region,
    list_fuel_contracts,
    get_latest_payment,
)

###############################################################################
# Thin, fully-documented wrappers expected by *smolagents*
###############################################################################

@_make_tool
def list_payment_categories_tool() -> List[Tuple[str, str]]:  # noqa: D401 – simple description
    """Return all payment category codes together with their descriptions.

    Args:
    Returns:
        A list of tuples ``(category_code, description)`` sorted alphabetically
        by ``category_code``.
    """

    return list_payment_categories()


@_make_tool
def get_category_code_tool(description_substring: str) -> Optional[str]:
    """Return the unique *category_code* whose description contains *description_substring*.

    Args:
        description_substring: Case-insensitive substring to match within the
            category description (e.g. "intra-system").
    Returns:
        The matching ``category_code`` or ``None`` if no match exists.
    """

    return get_category_code(description_substring)


@_make_tool
def list_operating_companies_tool() -> List[str]:
    """List every utility operating company present in the database.

    Args:
    Returns:
        A list of company names sorted alphabetically.
    """

    return list_operating_companies()


@_make_tool
def get_company_payments_tool(
    company_name: str,
    category_code: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> List[Tuple[str, float]]:
    """Retrieve payments for *company_name* limited to *category_code*.

    Args:
        company_name: Exact display name of the operating company
            (case-insensitive).
        category_code: Payment category code to filter on (e.g. "INTRA_SYS").
        start_date: Optional inclusive lower-bound date (``YYYY-MM-DD``).
        end_date:   Optional inclusive upper-bound date (``YYYY-MM-DD``).
    Returns:
        A list of tuples ``(effective_date, amount_million)`` ordered by date.
    """

    return get_company_payments(company_name, category_code, start_date, end_date)


@_make_tool
def get_company_region_tool(company_name: str) -> Optional[str]:
    """Return the two-letter region/state code for *company_name*.

    Args:
        company_name: Full display name of the utility operating company.
    Returns:
        Two-letter region/state code (e.g. "TX") or ``None`` if the company is
        not found in the database.
    """

    return get_company_region(company_name)


# ---------------------------------------------------------------------------
# Distraction / noise tools – *not required* for the optimal solution
# ---------------------------------------------------------------------------

@_make_tool
def list_fuel_contracts_tool(company_name: str) -> List[Dict[str, Any]]:
    """Return details of fuel-supply contracts for *company_name*.

    **Note:** This information is *not* required to solve the target task; it
    exists purely as a potential distraction.

    Args:
        company_name: Company for which to retrieve contract information.
    Returns:
        A list of dictionaries, each containing keys ``start_date``,
        ``end_date``, ``supplier``, ``volume_kt``, and ``price_per_t``.
    """

    return list_fuel_contracts(company_name)


@_make_tool
def get_latest_payment_tool(company_name: str, category_code: str) -> Optional[Tuple[str, float]]:
    """Return the most recent payment entry for the given parameters.

    Args:
        company_name: Operating company name (case-insensitive).
        category_code: Payment category code (e.g. "INTRA_SYS").
    Returns:
        A tuple ``(effective_date, amount_million)`` representing the latest
        record, or ``None`` if no record matches.
    """

    return get_latest_payment(company_name, category_code)


# ---------------------------------------------------------------------------
# Public export expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_payment_categories_tool,
    get_category_code_tool,
    list_operating_companies_tool,
    get_company_payments_tool,
    get_company_region_tool,
    # Noise / distraction tools ------------------------------------------------
    list_fuel_contracts_tool,
    get_latest_payment_tool,
]
