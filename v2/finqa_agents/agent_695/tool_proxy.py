from __future__ import annotations

"""tool_proxy.py – *smolagents*-compatible wrappers

Every public helper defined in ``tools_augmented.py`` is re-exported here as a
*smolagents* tool.  The only purpose of the wrapper functions is to decorate
(the original helpers are left untouched) and to provide **fully-specified
Google-style docstrings** so that *smolagents* can successfully derive a JSON
schema for each tool.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw helper imports from the augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_entity_ids_by_name_fragment,
    list_facilities_for_entity,
    search_facility_by_alias,
    get_facility_commitment_musd,
    get_letters_of_credit_musd,
    get_loans_outstanding_musd,
    add_numbers,
    compute_percentage,
    get_fx_rate,
)

# ---------------------------------------------------------------------------
# Decorated wrappers – *each* parameter is explicitly documented so that
# smolagents can auto-generate the JSON schema without errors.
# ---------------------------------------------------------------------------


@_make_tool
def find_entity_ids_by_name_fragment_tool(fragment: str) -> List[int]:
    """Return IDs of entities whose *entity_name* contains the provided text.

    Args:
        fragment: Case-insensitive substring to look for inside the
            ``entity_name`` column.

    Returns:
        A list of matching entity primary-key IDs (may be empty).
    """
    return find_entity_ids_by_name_fragment(fragment)


@_make_tool
def list_facilities_for_entity_tool(entity_id: int) -> List[Tuple[int, str]]:
    """List credit facilities for a specific borrower entity.

    Args:
        entity_id: Primary-key of the borrower entity (as found in the
            ``entities`` table).

    Returns:
        A list of ``(facility_id, facility_name)`` tuples sorted by ``facility_id``.
    """
    return list_facilities_for_entity(entity_id)


@_make_tool
def search_facility_by_alias_tool(alias_fragment: str) -> List[Tuple[int, str]]:
    """Search the *facility_aliases* table for a given text fragment.

    Args:
        alias_fragment: Case-insensitive substring to match inside the
            ``alias_text`` column.

    Returns:
        A list of ``(facility_id, facility_name)`` tuples that have at least
        one alias containing the fragment.  The list is sorted by
        ``facility_id``.
    """
    return search_facility_by_alias(alias_fragment)


@_make_tool
def get_facility_commitment_musd_tool(facility_id: int) -> float:
    """Retrieve the committed size of a credit facility.

    Args:
        facility_id: Primary-key of the credit facility as stored in
            ``credit_facilities.id``.

    Returns:
        The commitment amount expressed in *millions* of USD.
    """
    return get_facility_commitment_musd(facility_id)


@_make_tool
def get_letters_of_credit_musd_tool(facility_id: int, as_of_date: str) -> float:
    """Outstanding letters of credit for a facility on a specific date.

    Args:
        facility_id: Credit-facility primary key.
        as_of_date: ISO-formatted date string (YYYY-MM-DD) representing the
            reporting date.

    Returns:
        Amount of letters of credit outstanding on the date, in millions USD.
    """
    return get_letters_of_credit_musd(facility_id, as_of_date)


@_make_tool
def get_loans_outstanding_musd_tool(facility_id: int, as_of_date: str) -> float:
    """Outstanding drawn loans for a facility on a specific date.

    Args:
        facility_id: Credit-facility primary key.
        as_of_date: ISO-formatted date string (YYYY-MM-DD) representing the
            reporting date.

    Returns:
        Amount of loans outstanding on the date, in millions USD.
    """
    return get_loans_outstanding_musd(facility_id, as_of_date)


@_make_tool
def add_numbers_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of numeric values.

    Args:
        numbers: A list of numbers (``int`` or ``float``) to be added.

    Returns:
        The sum of the provided numbers as a ``float``.
    """
    return add_numbers(numbers)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute *numerator / denominator* and format as a percentage string.

    Args:
        numerator: The top part of the fraction.
        denominator: The bottom part of the fraction.  Must be non-zero.
        decimals: Number of decimal places to include in the formatted
            percentage (default is ``1``).

    Returns:
        Percentage string (e.g. ``"56.7%"``).
    """
    return compute_percentage(numerator, denominator, decimals)


@_make_tool
def get_fx_rate_tool(ccy: str, as_of_date: str) -> Optional[float]:
    """Retrieve an FX rate (mostly a distraction tool).

    Args:
        ccy: Three-letter ISO currency code (e.g., ``"EUR"``).
        as_of_date: ISO-formatted date string (YYYY-MM-DD).

    Returns:
        The USD exchange rate for the currency on the given date, or ``None``
        if the rate is not present in the database.
    """
    return get_fx_rate(ccy, as_of_date)


# ---------------------------------------------------------------------------
# Public export – list of all decorated tool objects
# ---------------------------------------------------------------------------

TOOLS = [
    find_entity_ids_by_name_fragment_tool,
    list_facilities_for_entity_tool,
    search_facility_by_alias_tool,
    get_facility_commitment_musd_tool,
    get_letters_of_credit_musd_tool,
    get_loans_outstanding_musd_tool,
    add_numbers_tool,
    compute_percentage_tool,
    get_fx_rate_tool,
]
