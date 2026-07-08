from __future__ import annotations
"""tool_proxy.py
Expose the helper functions implemented in ``tools_augmented.py`` as
*smolagents*-compatible tools so that **agent_runner.py** can import and use
them.

The only *tricky* requirement is that every wrapper function MUST have a
proper, fully-fledged docstring that explicitly documents **all** parameters
and the return value – otherwise *smolagents* cannot derive the JSON-schema
that gets sent to the LLM.  The previous version failed exactly because the
first wrapper (``find_company_id_tool``) lacked such detailed docstrings.
"""

from typing import Dict, List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying domain helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    calculate_dollar_value,
    convert_to_millions,
    describe_schema,
    find_company_id,
    get_latest_valuation_for_program,
    get_program_id_by_name,
    get_total_shares_in_year,
    get_valuation,
    list_award_programs,
    list_companies_in_sector,
    list_grants,
)

# ---------------------------------------------------------------------------
# 1.  Company-level tools
# ---------------------------------------------------------------------------


@_make_tool
def find_company_id_tool(legal_name: str) -> Optional[int]:
    """Return the internal numeric company id for an **exact** legal name.

    Args:
        legal_name: Full *legal* company name (case-sensitive match).

    Returns:
        ``int`` – the primary-key id if the company is found; otherwise ``None``.
    """

    return find_company_id(legal_name)


@_make_tool
def list_companies_in_sector_tool(sector: str) -> List[str]:
    """List all company names that operate in a specified sector.

    Args:
        sector: Sector label (e.g. "Insurance", "Finance").  The comparison is
            case-insensitive.

    Returns:
        A list of company legal names.  The list may be empty if no matches are
        found.
    """

    return list_companies_in_sector(sector)


# ---------------------------------------------------------------------------
# 2.  Award-program-level tools
# ---------------------------------------------------------------------------


@_make_tool
def list_award_programs_tool(company_id: int, award_type: Optional[str] = None) -> List[Dict]:  # type: ignore
    """List award-compensation programs for a company.

    Args:
        company_id: The ``companies.id`` primary-key.
        award_type: Optional filter such as "PSU", "RSU", or "Option".  If
            *None*, programs of all types are returned.

    Returns:
        A list of dictionaries with keys ``program_id``, ``program_name``, and
        ``award_type``.
    """

    return list_award_programs(company_id, award_type)


@_make_tool
def get_program_id_by_name_tool(company_id: int, partial_name: str) -> Optional[int]:
    """Retrieve a program id whose name *contains* the supplied substring.

    Args:
        company_id: The company identifier to search within.
        partial_name: Sub-string that should appear inside the ``program_name``
            column (case-sensitive ``LIKE`` search).

    Returns:
        The matching ``program_id`` if found, otherwise ``None``.
    """

    return get_program_id_by_name(company_id, partial_name)


# ---------------------------------------------------------------------------
# 3.  Grant-level tools
# ---------------------------------------------------------------------------


@_make_tool
def list_grants_tool(program_id: int, grant_year: Optional[int] = None) -> List[Dict]:  # type: ignore
    """List grants that belong to a particular award program.

    Args:
        program_id: Identifier of the award program.
        grant_year: Optional calendar year to filter grants.  If *None*, all
            years are returned.

    Returns:
        A list of dictionaries – one per grant – each containing
        ``grant_id``, ``grant_year``, ``grant_date`` and ``shares_granted``.
    """

    return list_grants(program_id, grant_year)


@_make_tool
def get_total_shares_in_year_tool(company_id: int, year: int) -> int:
    """Aggregate the total number of shares granted by a company in a year.

    Args:
        company_id: Company identifier.
        year: Calendar year for which the aggregation should be computed.

    Returns:
        Total shares granted (integer).  Returns ``0`` if no grants exist for
        that combination.
    """

    return get_total_shares_in_year(company_id, year)


# ---------------------------------------------------------------------------
# 4.  Valuation-level tools
# ---------------------------------------------------------------------------


@_make_tool
def get_valuation_tool(grant_id: int, valuation_type: str = "GrantDate") -> Optional[float]:
    """Fetch the fair-value per share for a grant / valuation type.

    Args:
        grant_id: Identifier of the grant.
        valuation_type: Valuation label to query – defaults to "GrantDate".

    Returns:
        ``float`` fair-value per share in USD if present; otherwise ``None``.
    """

    return get_valuation(grant_id, valuation_type)


@_make_tool
def get_latest_valuation_for_program_tool(program_id: int) -> Optional[Tuple[int, float]]:  # type: ignore
    """Return the most recent valuation recorded within a program.

    Args:
        program_id: Award program identifier.

    Returns:
        A tuple ``(grant_id, fair_value_per_share)`` reflecting the latest
        valuation, or ``None`` if the program has no valuations.
    """

    return get_latest_valuation_for_program(program_id)


# ---------------------------------------------------------------------------
# 5.  Math / conversion utilities
# ---------------------------------------------------------------------------


@_make_tool
def calculate_dollar_value_tool(shares: int, fair_value_per_share: float) -> float:
    """Compute *shares* × *fair_value_per_share*.

    Args:
        shares: Number of shares.
        fair_value_per_share: Dollar value of a single share.

    Returns:
        The total dollar amount (``float``).
    """

    return calculate_dollar_value(shares, fair_value_per_share)


@_make_tool
def convert_to_millions_tool(amount_usd: float, decimals: int = 1) -> float:
    """Convert a USD amount to **millions**, rounded to the requested precision.

    Args:
        amount_usd: Raw dollar amount.
        decimals: Number of decimal places to round to (default ``1``).

    Returns:
        Amount expressed in millions of USD.
    """

    return convert_to_millions(amount_usd, decimals)


# ---------------------------------------------------------------------------
# 6.  Debug / introspection helper
# ---------------------------------------------------------------------------


@_make_tool
def describe_schema_tool() -> str:
    """Return the SQL DDL for the underlying SQLite database.

    Args:
        None

    Returns:
        Multi-line string containing the ``CREATE TABLE`` statements for every
        table in the database – useful for debugging or exploration.
    """

    return describe_schema()


# ---------------------------------------------------------------------------
# The registry that **agent_runner.py** expects
# ---------------------------------------------------------------------------

TOOLS = [
    # Company tools
    find_company_id_tool,
    list_companies_in_sector_tool,
    # Program tools
    list_award_programs_tool,
    get_program_id_by_name_tool,
    # Grant tools
    list_grants_tool,
    get_total_shares_in_year_tool,
    # Valuation tools
    get_valuation_tool,
    get_latest_valuation_for_program_tool,
    # Math / conversion
    calculate_dollar_value_tool,
    convert_to_millions_tool,
    # Debug
    describe_schema_tool,
]
