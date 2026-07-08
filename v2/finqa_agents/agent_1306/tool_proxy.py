from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the finance-database helper functions contained in *tools_augmented.py*
as *smolagents*-compatible tools so that **agent_runner.py** can import and use
them.  Every function is wrapped with the ``@tool`` decorator from
``smolagents.tools`` which auto-generates the JSON schema consumed by
OpenAI-style function calling.

Only a subset of the available helpers is actually needed to solve the target
question, but we expose the full set (core + distractors) to mirror
``agent.py``.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_years,
    get_year_record,
    list_share_types,
    get_share_type_record,
    get_weighted_avg_shares,
    get_closing_price,
    get_equity_award_count,
)

###############################################################################
# Core tools – required to answer the question                                #
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:  # noqa: D401
    """Return a sorted list of all fiscal years in the database.

    Returns:
        List[int]: Fiscal years in ascending order.
    """

    return list_available_years()


@_make_tool
def get_year_record_tool(year: int) -> Dict[str, Any]:  # noqa: D401
    """Retrieve the *years* table record for a given fiscal year.

    Args:
        year (int): Fiscal year (e.g., 2014).

    Returns:
        Dict[str, Any]: Mapping with keys ``id`` and ``notes``.  Empty dict if
            the year is not present.
    """

    return get_year_record(year) or {}


@_make_tool
def list_share_types_tool() -> List[str]:  # noqa: D401
    """Return all share-type codes available in the database.

    Returns:
        List[str]: e.g. ["BASIC", "DILUTED", "ANTIDILUTIVE"].
    """

    return list_share_types()


@_make_tool
def get_share_type_record_tool(code: str) -> Dict[str, Any]:  # noqa: D401
    """Return the DB record for a share-type *code* (case-insensitive).

    Args:
        code (str): Share-type code, e.g. "DILUTED".

    Returns:
        Dict[str, Any]: Mapping with keys ``id`` and ``description`` – empty
            dict if *code* not found.
    """

    return get_share_type_record(code) or {}


@_make_tool
def get_weighted_avg_shares_tool(year_id: int, share_type_id: int) -> Optional[float]:  # noqa: D401,E501
    """Return weighted-average shares outstanding (millions) for a given key pair.

    Args:
        year_id (int): Surrogate key from the *years* table.
        share_type_id (int): Surrogate key from the *share_types* table.

    Returns:
        Optional[float]: Shares outstanding (millions). ``None`` if the
            combination is absent.
    """

    return get_weighted_avg_shares(year_id, share_type_id)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@_make_tool
def get_closing_price_tool(year: int) -> Optional[float]:  # noqa: D401
    """Return the company closing share price for *year* (distractor).

    Args:
        year (int): Fiscal year.

    Returns:
        Optional[float]: Closing share price in USD.
    """

    return get_closing_price(year)


@_make_tool
def get_equity_award_count_tool(year: int) -> Optional[int]:  # noqa: D401
    """Return the number of outstanding equity awards for *year* (distractor).

    Args:
        year (int): Fiscal year.

    Returns:
        Optional[int]: Count of awards (thousands).
    """

    return get_equity_award_count(year)

###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_available_years_tool,
    get_year_record_tool,
    list_share_types_tool,
    get_share_type_record_tool,
    get_weighted_avg_shares_tool,
    # Distraction tools -----------------------------------------------------
    get_closing_price_tool,
    get_equity_award_count_tool,
]
