from __future__ import annotations

"""tool_proxy.py – wraps the helper functions in *tools_augmented.py* with
smolagents’ `@tool` decorator so they can be invoked by the LLM.  All
arguments are documented explicitly in the docstrings because *smolagents*
parses them to construct the JSON schema for each tool.

The list `TOOLS` is what `agent_runner.py` imports and passes to the
`ToolCallingAgent`.
"""

from typing import List

# ---------------------------------------------------------------------------
# Domain-specific helpers – the real business logic lives in this module
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_security_categories,
    get_category_id,
    list_all_balance_sheet_dates,
    get_balance_sheet_date_id,
    get_security_cost_by_ids,
    get_security_market_value_by_ids,
    get_security_cost,
    get_security_market_value,
    # Distraction utilities (unused by the optimal solution but exposed anyway)
    get_fx_rate,
    portfolio_total_cost,
    compute_held_to_maturity_unrealised,
)

# ---------------------------------------------------------------------------
# smolagents – convert each helper into a *Tool* object
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool


@_make_tool
def list_all_security_categories_tool() -> List[str]:
    """Return every distinct investment-security *category* stored in the
    synthetic finance database.

    Args:
        None
    Returns:
        List[str]: Example → ["available-for-sale", "held-to-maturity", ...]
    """

    return list_all_security_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a human-readable *category_name* into its internal primary-key id.

    Args:
        category_name (str): Exact text name of the security category
            (e.g., "available-for-sale").
    Returns:
        int: The primary-key id associated with *category_name* in the DB.
    """

    return get_category_id(category_name)


@_make_tool
def list_all_balance_sheet_dates_tool() -> List[str]:
    """Return all balance-sheet dates recorded in the database (ISO YYYY-MM-DD).

    Args:
        None
    Returns:
        List[str]: Sorted list of date strings, e.g. ["2004-03-31", ...].
    """

    return list_all_balance_sheet_dates()


@_make_tool
def get_balance_sheet_date_id_tool(bs_date: str) -> int:
    """Convert a balance-sheet date string into its internal primary-key id.

    Args:
        bs_date (str): Date in ISO format, e.g. "2005-03-31".
    Returns:
        int: Primary-key id that identifies *bs_date* inside the DB.
    """

    return get_balance_sheet_date_id(bs_date)


@_make_tool
def get_security_cost_by_ids_tool(category_id: int, date_id: int) -> int:
    """Return the amortised *cost* for a (category_id, date_id) key pair.

    Args:
        category_id (int): Primary-key id of the security category.
        date_id (int): Primary-key id of the balance-sheet date.
    Returns:
        int: Amortised cost expressed in whole US dollars.
    """

    return get_security_cost_by_ids(category_id, date_id)


@_make_tool
def get_security_market_value_by_ids_tool(category_id: int, date_id: int) -> int:
    """Return the fair *market value* for a (category_id, date_id) key pair.

    Args:
        category_id (int): Primary-key id of the security category.
        date_id (int): Primary-key id of the balance-sheet date.
    Returns:
        int: Market value expressed in whole US dollars.
    """

    return get_security_market_value_by_ids(category_id, date_id)


# ---------------------------------------------------------------------------
# Convenience wrappers that accept human-readable identifiers
# ---------------------------------------------------------------------------

@_make_tool
def get_security_cost_tool(category_name: str, bs_date: str) -> int:
    """Return the amortised *cost* given human-readable identifiers.

    Args:
        category_name (str): Name of the security category.
        bs_date (str): Balance-sheet date in ISO format (e.g., "2005-03-31").
    Returns:
        int: Amortised cost (USD) for the specified inputs.
    """

    return get_security_cost(category_name, bs_date)


@_make_tool
def get_security_market_value_tool(category_name: str, bs_date: str) -> int:
    """Return the fair *market value* given human-readable identifiers.

    Args:
        category_name (str): Name of the security category.
        bs_date (str): Balance-sheet date in ISO format (e.g., "2005-03-31").
    Returns:
        int: Market value (USD) for the specified inputs.
    """

    return get_security_market_value(category_name, bs_date)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal solution
# ---------------------------------------------------------------------------

@_make_tool
def get_fx_rate_tool(currency: str, as_of: str) -> float:
    """Return the *currency* → USD FX rate for the given date (decoy tool).

    Args:
        currency (str): ISO 3-letter currency code (e.g., "EUR").
        as_of (str): Date of the FX rate in ISO format (e.g., "2005-03-31").
    Returns:
        float: FX rate expressed as units of *currency* per 1 USD.
    """

    return get_fx_rate(currency, as_of)


@_make_tool
def portfolio_total_cost_tool(category_name: str) -> int:
    """Return the total amortised *cost* across all dates for *category_name*.

    Args:
        category_name (str): Name of the security category.
    Returns:
        int: Aggregate cost (USD).  Provided mainly as a distractor.
    """

    return portfolio_total_cost(category_name)


@_make_tool
def compute_held_to_maturity_unrealised_tool(bs_date: str) -> int:
    """Return unrealised gain/loss for the held-to-maturity portfolio (decoy).

    Args:
        bs_date (str): Balance-sheet date in ISO format (e.g., "2005-03-31").
    Returns:
        int: cost − market_value (USD) for the held-to-maturity securities.
    """

    return compute_held_to_maturity_unrealised(bs_date)


# ---------------------------------------------------------------------------
# Public – list of all Tool objects consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_security_categories_tool,
    get_category_id_tool,
    list_all_balance_sheet_dates_tool,
    get_balance_sheet_date_id_tool,
    get_security_cost_by_ids_tool,
    get_security_market_value_by_ids_tool,
    get_security_cost_tool,
    get_security_market_value_tool,
    # Distraction tools
    get_fx_rate_tool,
    portfolio_total_cost_tool,
    compute_held_to_maturity_unrealised_tool,
]