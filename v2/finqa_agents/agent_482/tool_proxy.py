from __future__ import annotations

"""tool_proxy.py – exposes the augmented finance-domain helpers as
smolagents-compatible *tools* so that ``agent_runner.py`` can import and use
them.

Each wrapper simply delegates to the underlying implementation living in
``tools_augmented.py`` but **adds a full Google-style docstring** describing
*every* argument and the return value.  The smolagents ``@tool`` decorator
parses this docstring to build a JSON schema; if any parameter description is
missing, an exception will be raised.  Therefore we are meticulous about the
formatting below.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the real workhorses -------------------------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_items as _search_items,
    get_item_id as _get_item_id,
    get_yearly_balance as _get_yearly_balance,
    compute_percentage_change as _compute_pct_change,
    get_quarterly_balance as _get_quarterly_balance,  # distraction
    list_fx_rates as _list_fx_rates,                  # distraction
    get_yearly_balance_by_name as _get_yearly_balance_by_name,
)

# ---------------------------------------------------------------------------
# Core tool wrappers (needed for the optimal reasoning path) -----------------
# ---------------------------------------------------------------------------


@_make_tool
def search_items_tool(keyword: str) -> List[str]:
    """Return names of database line-items that *contain* ``keyword``.

    Args:
        keyword: Sub-string to look for (case-insensitive).

    Returns:
        A list of matching item names sorted alphabetically.
    """

    return _search_items(keyword)


@_make_tool
def get_item_id_tool(item_name: str) -> int:
    """Translate ``item_name`` into its internal integer identifier.

    Args:
        item_name: Exact line-item name (case-insensitive).

    Returns:
        The primary-key ``item_id`` corresponding to *item_name*.
    """

    return _get_item_id(item_name)


@_make_tool
def get_yearly_balance_tool(item_id: int, year: int) -> float:
    """Fetch an item's balance for a given fiscal year.

    Args:
        item_id: Identifier obtained from :pyfunc:`get_item_id_tool`.
        year: Four-digit fiscal year (e.g. ``2014``).

    Returns:
        The amount in *millions of USD* recorded for ``item_id`` in ``year``.
    """

    return _get_yearly_balance(item_id, year)


@_make_tool
def compute_percentage_change_tool(
    new_value: float, old_value: float, decimals: int = 1
) -> str:
    """Compute percentage change from ``old_value`` to ``new_value``.

    Args:
        new_value: Numeric value for the newer period.
        old_value: Numeric value for the baseline / older period.
        decimals: Number of decimal places to show in the output string.

    Returns:
        A formatted percentage string such as ``"3.3%"``.
    """

    return _compute_pct_change(new_value, old_value, decimals)

# ---------------------------------------------------------------------------
# Supplementary / distraction wrappers --------------------------------------
# ---------------------------------------------------------------------------


@_make_tool
def get_quarterly_balance_tool(item_id: int, year: int, quarter: int) -> float:
    """Return an item's quarterly balance (usually *not* needed).

    Args:
        item_id: Internal identifier of the requested line-item.
        year: Fiscal year (e.g. ``2014``).
        quarter: Quarter number (1-4).

    Returns:
        Balance in *millions of USD* for the specified quarter.
    """

    return _get_quarterly_balance(item_id, year, quarter)


@_make_tool
def list_fx_rates_tool(year: int) -> List[Tuple[str, float]]:
    """List currency FX rates to USD for ``year`` (pure distraction).

    Args:
        year: Calendar year of interest (e.g. ``2014``).

    Returns:
        A list of tuples ``(currency_code, rate_to_usd)`` sorted alphabetically.
    """

    return _list_fx_rates(year)


@_make_tool
def get_yearly_balance_by_name_tool(item_name: str, year: int) -> float:
    """Convenience alias: yearly balance lookup directly by *name*.

    Args:
        item_name: Exact line-item name.
        year: Fiscal year of interest.

    Returns:
        Balance in *millions of USD* for ``item_name`` in ``year``.
    """

    return _get_yearly_balance_by_name(item_name, year)

# ---------------------------------------------------------------------------
# Aggregate into the list expected by *agent_runner.py* ----------------------
# ---------------------------------------------------------------------------

TOOLS = [
    search_items_tool,
    get_item_id_tool,
    get_yearly_balance_tool,
    compute_percentage_change_tool,
    # --- distraction tools -------------------------------------------------
    get_quarterly_balance_tool,
    list_fx_rates_tool,
    # --- convenience alias -------------------------------------------------
    get_yearly_balance_by_name_tool,
]
