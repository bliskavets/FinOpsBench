from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Thin *smolagents* wrappers around the bare helper functions defined in
`tools_augmented.py`.  The sole purpose of this module is to expose an
array called ``TOOLS`` that *agent_runner.py* can import and pass to a
``ToolCallingAgent`` instance.

The wrapped functions are **identical** in behaviour to their counterparts
in *tools_augmented.py* – only the signatures / doc-strings are expanded so
that ``smolagents.tools.tool`` can auto-generate the JSON-schema that large
language-models need for function calling.
"""

from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party import – provide a graceful fallback when smolagents is absent
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – unit-tests may stub this

    def _make_tool(fn):  # type: ignore
        """No-op decorator used when *smolagents* is unavailable."""

        return fn

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our synthetic-finance toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_instruments,
    get_instrument_id,
    get_carrying_value,
    compute_percentage_difference,
    get_fair_value,
    list_hedge_types,
    get_average_interest_rate,
)

# ---------------------------------------------------------------------------
# Public tool wrappers
# ---------------------------------------------------------------------------


@_make_tool
def search_instruments_tool(keyword: str) -> List[str]:
    """Search *instruments* table for names containing the supplied keyword.

    Args:
        keyword: Case-insensitive substring to look for, e.g. "long-term debt".

    Returns:
        Alphabetically sorted list of instrument names containing *keyword*.
        If no matches are found an empty list is returned.
    """

    return search_instruments(keyword)


@_make_tool
def get_instrument_id_tool(name: str) -> int:
    """Resolve an *exact* instrument name to its numeric primary-key id.

    Args:
        name: Canonical instrument name as stored in the DB, e.g.
            "long-term debt excluding current portion".

    Returns:
        Integer id of the instrument.  A ``ValueError`` is raised when the
        name does not exist in the database.
    """

    return get_instrument_id(name)


@_make_tool
def get_carrying_value_tool(instrument_id: int, year: int) -> float:
    """Retrieve the carrying value (in millions USD) for a given year.

    Args:
        instrument_id: Numeric id obtained via ``get_instrument_id_tool``.
        year: Fiscal year of interest (e.g., 2012).

    Returns:
        Carrying value expressed in *millions* of USD.
    """

    return get_carrying_value(instrument_id, year)


@_make_tool
def compute_percentage_difference_tool(new_value: float, reference_value: float) -> float:
    """Compute percentage change between two numbers.

    Args:
        new_value: The more recent/target value.
        reference_value: The earlier/baseline value.

    Returns:
        Percentage change calculated as ``((new − reference) / reference) * 100``.
    """

    return compute_percentage_difference(new_value, reference_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools (not required for optimal reasoning)
# ---------------------------------------------------------------------------

@_make_tool
def get_fair_value_tool(instrument_id: int, year: int) -> float:
    """Return the *fair* value (in millions USD) for an instrument & year.

    Args:
        instrument_id: Numeric id of the instrument.
        year: Fiscal year of interest.

    Returns:
        The fair value expressed in millions of USD.
    """

    return get_fair_value(instrument_id, year)


@_make_tool
def list_hedge_types_tool(instrument_id: int) -> List[str]:
    """List distinct hedge types linked to a particular instrument.

    Args:
        instrument_id: Numeric id of the instrument.

    Returns:
        A list of hedge-type strings, e.g. ["interest-rate swap", "cash flow hedge"].
    """

    return list_hedge_types(instrument_id)


@_make_tool
def get_average_interest_rate_tool(start_year: int, end_year: int) -> Optional[float]:
    """Average the stored synthetic interest rates for an inclusive year range.

    Args:
        start_year: First year in the range (must be ≤ *end_year*).
        end_year: Last year in the range.

    Returns:
        Arithmetic mean of the yearly rates, or ``None`` if no data exist for
        the supplied range.
    """

    return get_average_interest_rate(start_year, end_year)


# ---------------------------------------------------------------------------
# The list that *agent_runner.py* needs
# ---------------------------------------------------------------------------

TOOLS = [
    search_instruments_tool,
    get_instrument_id_tool,
    get_carrying_value_tool,
    compute_percentage_difference_tool,
    get_fair_value_tool,
    list_hedge_types_tool,
    get_average_interest_rate_tool,
]
