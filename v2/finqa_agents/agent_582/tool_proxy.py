from __future__ import annotations

"""tool_proxy.py
---------------------------------------------------------------------
This module exposes *smolagents*-compatible tool wrappers around the
helper functions defined in ``tools_augmented.py``.  It is imported by
``agent_runner.py`` which expects a top-level variable called **TOOLS** –
a list that contains *all* decorated tool functions.
---------------------------------------------------------------------
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ------------------------------------------------------------------
# Source helpers (business logic lives here)
# ------------------------------------------------------------------
from tools_augmented import (
    find_company_id,
    list_commitment_types_for_company,
    get_commitment_type_id,
    get_schedule_amount,
    total_commitment_amount,
    get_recent_credit_rating,
    get_covenant_limit,
    list_all_companies,
    describe_commitment_type,
)

###############################################################################
# Primary tools – required for the “capital-leases” percentage question
###############################################################################

@_make_tool
def find_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric ID of *company_name* (case-insensitive).

    Args:
        company_name: Company name such as "NIKE, Inc.".
    Returns:
        Primary-key ID if the company exists, otherwise ``None``.
    """
    return find_company_id(company_name)


@_make_tool
def list_commitment_types_for_company_tool(company_id: int) -> List[str]:
    """List commitment descriptions tracked for *company_id*.

    Args:
        company_id: ID obtained from :pyfunc:`find_company_id_tool`.
    Returns:
        Alphabetically sorted list of commitment-type descriptions.
    """
    return list_commitment_types_for_company(company_id)


@_make_tool
def get_commitment_type_id_tool(company_id: int, description: str) -> Optional[int]:
    """Translate (*company_id*, *description*) → *commitment_type_id*.

    Args:
        company_id: Internal company identifier.
        description: Commitment description, e.g. "capital leases".
    Returns:
        The internal commitment-type ID or ``None`` if absent.
    """
    return get_commitment_type_id(company_id, description)


@_make_tool
def get_schedule_amount_tool(commitment_type_id: int, fiscal_year: int) -> Optional[float]:
    """Return scheduled amount (millions USD) for a fiscal year.

    Args:
        commitment_type_id: Result of ``get_commitment_type_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g. 2016) or 9999 for thereafter.
    Returns:
        Amount in millions of USD, or ``None`` if not found.
    """
    return get_schedule_amount(commitment_type_id, fiscal_year)


@_make_tool
def total_commitment_amount_tool(commitment_type_id: int) -> Optional[float]:
    """Sum scheduled amounts across *all* fiscal years.

    Args:
        commitment_type_id: Result of ``get_commitment_type_id_tool``.
    Returns:
        Total amount in millions of USD, or ``None`` if no data.
    """
    return total_commitment_amount(commitment_type_id)

###############################################################################
# Supplemental / distraction tools – *not* needed for the optimal plan
###############################################################################

@_make_tool
def get_recent_credit_rating_tool(company_name: str, agency: str = "S&P") -> Optional[str]:
    """Return the most recent rating for *company_name* from *agency*.

    Args:
        company_name: Company name to query.
        agency: Rating agency (default "S&P").
    Returns:
        Rating string such as "AA-", or ``None`` if absent.
    """
    return get_recent_credit_rating(company_name, agency)


@_make_tool
def get_covenant_limit_tool(company_name: str, covenant: str) -> Optional[str]:
    """Fetch the textual covenant limit for *company_name*.

    Args:
        company_name: Target company.
        covenant: Covenant description.
    Returns:
        Covenant limit text, or ``None`` if not present.
    """
    return get_covenant_limit(company_name, covenant)


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return every company name stored in the database."""
    return list_all_companies()


@_make_tool
def describe_commitment_type_tool(company_id: int, description: str) -> Optional[Tuple[int, List[int]]]:
    """Return ``(commitment_type_id, [fiscal_years])`` metadata tuple.

    Args:
        company_id: Internal company identifier.
        description: Commitment description.
    Returns:
        Tuple with ID and list of fiscal years, or ``None`` if absent.
    """
    return describe_commitment_type(company_id, description)

# ------------------------------------------------------------------
# Public export – list of all decorated tools expected by agent_runner
# ------------------------------------------------------------------

TOOLS = [
    find_company_id_tool,
    list_commitment_types_for_company_tool,
    get_commitment_type_id_tool,
    get_schedule_amount_tool,
    total_commitment_amount_tool,
    # Extras
    get_recent_credit_rating_tool,
    get_covenant_limit_tool,
    list_all_companies_tool,
    describe_commitment_type_tool,
]