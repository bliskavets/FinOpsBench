from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the Loews-Hotels *augmented* tools to the HuggingFace **smolagents**
library.

Each callable imported from ``tools_augmented`` is wrapped with the
``@_make_tool`` decorator so that *smolagents* can auto-derive the JSON
schema that OpenAI-style models need for function calling.  The decorator
expects the docstring to follow a Google-style (or similar) *Args/Returns*
layout.  The previous version was missing those sections, causing
``DocstringParsingException``.  This file fixes that by providing complete
argument and return descriptions for every tool.

The list ``TOOLS`` – exported at the bottom – is what ``agent_runner.py``
imports and passes to ``ToolCallingAgent``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level (unwrapped) functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_hotel_id,
    get_latest_contract_id,
    get_contract_expiry_year_by_id,
    get_primary_renewal_years,
    add_years,
    list_hotels_by_segment,
    get_contract_start_year,
)

# ---------------------------------------------------------------------------
# Wrapped versions with fully-specified docstrings
# ---------------------------------------------------------------------------


@_make_tool
def get_hotel_id_tool(hotel_name: str) -> int:
    """Return the internal numeric identifier of a hotel.

    Args:
        hotel_name: The *exact* (case-insensitive) name of the hotel whose ID
            should be retrieved.

    Returns:
        An integer that uniquely identifies the hotel inside the synthetic
        database.
    """

    return get_hotel_id(hotel_name)


@_make_tool
def get_latest_contract_id_tool(hotel_id: int) -> int:
    """Return the *latest* contract_id associated with a hotel.

    Args:
        hotel_id: Numeric identifier previously obtained from
            ``get_hotel_id_tool``.

    Returns:
        The contract_id (integer) for the contract whose *expiry_year* is
        greatest.  Ties are resolved deterministically by the underlying
        tool.
    """

    return get_latest_contract_id(hotel_id)


@_make_tool
def get_contract_expiry_year_by_id_tool(contract_id: int) -> int:
    """Return the base (pre-renewal) expiry year of a contract.

    Args:
        contract_id: Identifier produced by ``get_latest_contract_id_tool``.

    Returns:
        Four-digit calendar year representing when the contract would end
        *without* considering any renewal clauses.
    """

    return get_contract_expiry_year_by_id(contract_id)


@_make_tool
def get_primary_renewal_years_tool(contract_id: int) -> int:
    """Return the length of the first renewal term for a contract.

    Args:
        contract_id: Identifier of the contract whose renewal clause should be
            inspected.

    Returns:
        Integer number of years in the *first* renewal term.  Zero if the
        contract cannot be renewed.
    """

    return get_primary_renewal_years(contract_id)


@_make_tool
def add_years_tool(start_year: int, delta_years: int) -> int:
    """Add a number of years to a starting calendar year.

    Args:
        start_year: Base year (e.g., 2018).
        delta_years: Number of years to add (e.g., 5).

    Returns:
        The resulting calendar year after the addition (e.g., 2023).
    """

    return add_years(start_year, delta_years)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools
# ---------------------------------------------------------------------------

@_make_tool
def list_hotels_by_segment_tool(segment: str) -> List[str]:
    """List hotel names that belong to a specific *segment*.

    Args:
        segment: One of "owned", "leased" or "managed".

    Returns:
        A list of hotel names operating under the specified segment.
    """

    return list_hotels_by_segment(segment)


@_make_tool
def get_contract_start_year_tool(contract_id: int) -> Optional[int]:
    """Return the *start* year of a contract.

    Args:
        contract_id: Identifier of the contract whose commencement year is
            requested.

    Returns:
        The calendar year in which the contract began, or ``None`` if the
        value is unavailable.
    """

    return get_contract_start_year(contract_id)


# ---------------------------------------------------------------------------
# Public list consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    get_hotel_id_tool,
    get_latest_contract_id_tool,
    get_contract_expiry_year_by_id_tool,
    get_primary_renewal_years_tool,
    add_years_tool,
    # supplementary
    list_hotels_by_segment_tool,
    get_contract_start_year_tool,
]
