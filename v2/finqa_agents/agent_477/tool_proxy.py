from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose Smol Agents-compatible wrappers for every helper defined in
*tools_augmented.py*.  Each wrapper is decorated with ``@_make_tool`` and
contains a fully-specified Google-style docstring so that **smolagents** can
successfully convert the signature into an OpenAI-function-calling JSON
schema.
"""
from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool  # noqa: WPS433 – third-party

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_company_id,
    list_buyback_programs,
    get_yearly_shares_repurchased,
    get_monthly_shares_for_program,
    get_authorised_shares,
    list_q4_months,
)

###############################################################################
# Wrappers that turn regular Python callables into **smolagents** Tools       #
###############################################################################


@_make_tool
def lookup_company_id_tool(company_name: str) -> int:  # noqa: D401
    """Return the numeric id used in the database for *company_name*.

    Args:
        company_name: The exact (case-insensitive) company name, for example
            "UPC Corp".

    Returns:
        Integer primary-key id corresponding to the supplied company name.
    """

    return lookup_company_id(company_name)


@_make_tool
def list_buyback_programs_tool(company_id: int) -> List[Dict[str, Any]]:  # noqa: D401
    """List every share-repurchase programme belonging to *company_id*.

    Args:
        company_id: Internal numeric id obtained from ``lookup_company_id_tool``.

    Returns:
        A list of dictionaries.  Each dictionary contains: ``program_id``,
        ``program_name``, ``start_date``, ``end_date`` and
        ``authorised_shares``.
    """

    return list_buyback_programs(company_id)


@_make_tool
def get_yearly_shares_repurchased_tool(company_id: int, year: int) -> int:  # noqa: D401
    """Total shares the company repurchased in the specified *year*.

    Args:
        company_id: Numeric company identifier.
        year: Calendar year as an integer (e.g. ``2018``).

    Returns:
        The total number of shares repurchased during the given year.
    """

    return get_yearly_shares_repurchased(company_id, year)


@_make_tool
def get_monthly_shares_for_program_tool(  # noqa: D401
    program_id: int, year: int, month_abbrev: str
) -> int:
    """Aggregate shares repurchased in a single month of a programme.

    Args:
        program_id: Numeric id of the buy-back programme.
        year: Calendar year (e.g. ``2018``).
        month_abbrev: Three-letter English month abbreviation with initial
            capital letter (e.g. ``"Oct"``).

    Returns:
        The total number of shares repurchased during the specified month.
    """

    return get_monthly_shares_for_program(program_id, year, month_abbrev)


@_make_tool
def get_authorised_shares_tool(program_id: int) -> int:  # noqa: D401
    """Maximum number of shares authorised for *program_id*.

    Args:
        program_id: Numeric id of the share-repurchase programme.

    Returns:
        The total number of shares the board authorised for repurchase under
        the specified programme.
    """

    return get_authorised_shares(program_id)


@_make_tool
def list_q4_months_tool() -> List[str]:  # noqa: D401
    """Return the canonical list of month abbreviations constituting Q4.

    Args:
        None

    Returns:
        A list ``["Oct", "Nov", "Dec"]``.
    """

    return list_q4_months()


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    lookup_company_id_tool,
    list_buyback_programs_tool,
    get_yearly_shares_repurchased_tool,
    get_monthly_shares_for_program_tool,
    get_authorised_shares_tool,  # not strictly required but harmless
    list_q4_months_tool,
]
