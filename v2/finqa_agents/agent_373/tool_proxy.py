from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented-database helper functions as JSON-callable tools that the
*smolagents* framework can work with.  The list called ``TOOLS`` is imported
by *agent_runner.py*.

IMPORTANT:  Every function decorated with ``@_make_tool`` **must have** an
explicit return-type annotation *and* a docstring that documents **all** of its
parameters (otherwise smolagents will refuse to build a JSON schema for it).
"""

from typing import List, Optional, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw helper functions that hit the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id,
    get_filings_for_entity_on_date,
    get_cumulative_return_from_filing,
    search_entities,
    calculate_difference,
    format_as_percentage,
    get_dividend,
)

###############################################################################
# Thin wrappers around the helpers
###############################################################################


@_make_tool
def get_entity_id_tool(entity_name: str) -> int:
    """Return the internal numeric identifier for a market *entity*.

    Args:
        entity_name: Exact legal name of the company or index (case-insensitive).

    Returns:
        Primary-key value from the ``entities`` table.
    """

    return get_entity_id(entity_name)


@_make_tool
def get_filings_for_entity_on_date_tool(entity_id: int, display_date: str) -> List[int]:
    """List filing IDs that disclose cumulative-return data for *display_date*.

    Args:
        entity_id: Identifier obtained from :pyfunc:`get_entity_id_tool`.
        display_date: Date string in **MM/DD/YYYY** format (e.g. ``"12/31/2014"``).

    Returns:
        A list (possibly empty) of filing primary-key integers.
    """

    return get_filings_for_entity_on_date(entity_id, display_date)


@_make_tool
def get_cumulative_return_from_filing_tool(filing_id: int) -> float:
    """Fetch the cumulative-return value stored in a specific filing.

    Args:
        filing_id: Identifier returned by :pyfunc:`get_filings_for_entity_on_date_tool`.

    Returns:
        The cumulative-return figure as a float.
    """

    return get_cumulative_return_from_filing(filing_id)


@_make_tool
def calculate_difference_tool(minuend: Union[int, float], subtrahend: Union[int, float]) -> float:
    """Compute ``minuend − subtrahend`` rounded to two decimals.

    Args:
        minuend: First operand – the number from which *subtrahend* will be subtracted.
        subtrahend: Second operand that will be subtracted from *minuend*.

    Returns:
        The arithmetic difference rounded to two decimal places.
    """

    return calculate_difference(minuend, subtrahend)


@_make_tool
def format_as_percentage_tool(value: Union[int, float]) -> str:
    """Format *value* as a percentage string with exactly two decimal places.

    Args:
        value: Numeric value that should be rendered as a percentage.

    Returns:
        A string like ``"18.74%"``.
    """

    return format_as_percentage(value)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools (not needed for optimal solution)
# ---------------------------------------------------------------------------


@_make_tool
def search_entities_tool(keyword: str, max_results: int = 10) -> List[str]:
    """Return entity names that *contain* the supplied *keyword*.

    Args:
        keyword: Sub-string to look for (case-insensitive).
        max_results: Maximum number of names to return (default: ``10``).

    Returns:
        A list of matching entity names (can be empty).
    """

    return search_entities(keyword, max_results)


@_make_tool
def get_dividend_tool(entity_name: str, display_date: str) -> Optional[float]:
    """Fetch dividend information for *entity_name* on *display_date*.

    This is a decoy tool – it is **not** required to answer the main question.

    Args:
        entity_name: Company or index name.
        display_date: Date in **MM/DD/YYYY** format.

    Returns:
        Dividend amount as ``float`` if present, otherwise ``None``.
    """

    return get_dividend(entity_name, display_date)

# ---------------------------------------------------------------------------
# Public registry consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_entity_id_tool,
    get_filings_for_entity_on_date_tool,
    get_cumulative_return_from_filing_tool,
    calculate_difference_tool,
    format_as_percentage_tool,
    search_entities_tool,  # noise
    get_dividend_tool,     # noise
]
