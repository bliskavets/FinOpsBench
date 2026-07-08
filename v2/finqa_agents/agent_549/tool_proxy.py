from __future__ import annotations

"""tool_proxy.py
---------------------------------------------------------------------
This module exposes **exactly** the same public helpers that exist in
`tools_augmented.py`, but each one is wrapped with the
`@smolagents.tools.tool` decorator so that a *smolagents* `ToolCallingAgent`
can discover and invoke them.

Nothing in this file contains business logic – every wrapper just passes the
call through to the real implementation in `tools_augmented.py`.
---------------------------------------------------------------------
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually talk to the SQLite database.
# ---------------------------------------------------------------------------
from tools_augmented import (
    aggregate_prices,
    fetch_contract_ids_by_year,
    get_contract_summary,
    get_price_for_contract_and_term,
    get_random_mark_prices,
    list_expiration_years,
    list_term_types_for_contract,
)

###############################################################################
# Thin wrappers that turn every low-level helper into an *agent-callable* Tool
###############################################################################


@_make_tool
def list_expiration_years_tool() -> List[int]:
    """Return every expiration year for which derivative contracts exist.

    Returns:
        List[int]: Sorted list of four-digit years (e.g. ``[2008, 2009, 2010]``).
    """

    return list_expiration_years()


@_make_tool
def fetch_contract_ids_by_year_tool(expiration_year: int) -> List[int]:
    """Return the internal identifiers of **all** contracts expiring in the given year.

    Args:
        expiration_year (int): Four-digit year, e.g. ``2009``.

    Returns:
        List[int]: Contract IDs to be used with the other inspection tools.
    """

    return fetch_contract_ids_by_year(expiration_year)


@_make_tool
def get_contract_summary_tool(contract_id: int) -> Dict[str, Any]:
    """Return a human-oriented summary for a single contract.

    Args:
        contract_id (int): Identifier obtained from
            ``fetch_contract_ids_by_year_tool``.

    Returns:
        Dict[str, Any]: Keys – ``id``, ``option_type``, ``expiration_year``,
        ``volume_per_day``, ``description``.
    """

    return get_contract_summary(contract_id)


@_make_tool
def list_term_types_for_contract_tool(contract_id: int) -> List[str]:
    """List every monetary *term_type* stored for the specified contract.

    Args:
        contract_id (int): Contract identifier.

    Returns:
        List[str]: Term types, e.g. ``["average_exercise", "fixed_swap_price"]``.
    """

    return list_term_types_for_contract(contract_id)


@_make_tool
def get_price_for_contract_and_term_tool(contract_id: int, term_type: str) -> float:
    """Return the price associated with a single (*contract*, *term_type*) pair.

    Args:
        contract_id (int): Contract identifier.
        term_type (str): Monetary term type (case-insensitive).

    Returns:
        float: Price in USD per barrel.
    """

    return get_price_for_contract_and_term(contract_id, term_type)


@_make_tool
def aggregate_prices_tool(expiration_year: int, option_type: str, term_type: str) -> List[float]:
    """Convenience helper that returns *all* prices matching the three filters.

    Args:
        expiration_year (int): Four-digit expiration year.
        option_type (str): Option kind, e.g. ``"put"`` or ``"call"``.
        term_type (str): Monetary term type, e.g. ``"average_exercise"``.

    Returns:
        List[float]: Prices (USD) satisfying the criteria.
    """

    return aggregate_prices(expiration_year, option_type, term_type)


@_make_tool
def get_random_mark_prices_tool(contract_id: int, n: int = 3) -> List[float]:
    """Return up to *n* random historical mark prices for the contract.
    Primarily a distraction – not needed for solving the target question.

    Args:
        contract_id (int): Contract identifier.
        n (int, optional): Maximum number of marks to return. Defaults to 3.

    Returns:
        List[float]: Historical prices in USD.
    """

    return get_random_mark_prices(contract_id, n)


# ---------------------------------------------------------------------------
# Public export – the agent_runner imports this constant directly.
# ---------------------------------------------------------------------------

TOOLS = [
    list_expiration_years_tool,
    fetch_contract_ids_by_year_tool,
    get_contract_summary_tool,
    list_term_types_for_contract_tool,
    get_price_for_contract_and_term_tool,
    aggregate_prices_tool,
    get_random_mark_prices_tool,  # distractor tool (harmless)
]  # yapf: disable
