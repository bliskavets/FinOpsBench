from __future__ import annotations

"""tool_proxy.py – bridges the domain helpers in *tools_augmented.py* with
HuggingFace's *smolagents* library.

Each wrapper is decorated with ``@smolagents.tools.tool`` so that the LLM
agent can discover and invoke it.  The docstrings strictly follow the style
expected by *smolagents*: every function description lists **all** arguments
under an "Args:" section and provides a "Returns:" section.  Omitting these
fields would make the JSON-schema generation inside *smolagents* fail.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain logic
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_item_categories,
    list_items_in_category,
    search_accounting_items,
    get_item_balance,
    list_available_dates,
    compute_percentage,
    get_previous_year_balance,
)

###############################################################################
# Tool wrappers (1-to-1 mapping to the original helpers)
###############################################################################


@_make_tool
def list_item_categories_tool() -> List[str]:
    """Return every top-level accounting category stored in the database.

    Args:
    Returns:
        A list of category names **sorted alphabetically**.
    """
    return list_item_categories()


@_make_tool
def list_items_in_category_tool(category_name: str) -> List[Dict]:
    """List all accounting items that belong to a specific category.

    Args:
        category_name: Exact name of the category (e.g. ``"tax_liabilities"``).

    Returns:
        A list where each element is a dict with keys ``code`` and
        ``description`` describing the matching accounting item.
    """
    return list_items_in_category(category_name)


@_make_tool
def search_accounting_items_tool(keyword: str) -> List[Dict]:
    """Fuzzy-search accounting *descriptions* for a keyword.

    Args:
        keyword: Case-insensitive substring to match against item descriptions
            (e.g. ``"goodwill"``).

    Returns:
        A list of dicts (``code``, ``description``) for every matching item,
        sorted by item code.
    """
    return search_accounting_items(keyword)


@_make_tool
def get_item_balance_tool(item_code: str, as_of_date: str) -> float:
    """Fetch the monetary amount (in millions) for one item on one date.

    Args:
        item_code: Technical code of the accounting item (e.g. ``"sg_and_a_expenses"``).
        as_of_date: ISO date string ``YYYY-MM-DD`` specifying the balance date.

    Returns:
        The amount expressed in *millions* of the stated currency (usually USD).
    """
    return get_item_balance(item_code, as_of_date)


@_make_tool
def list_available_dates_tool(item_code: str) -> List[str]:
    """Return all dates for which a given item has recorded balances.

    Args:
        item_code: Technical code of the accounting item.

    Returns:
        Chronologically sorted list of ISO date strings.
    """
    return list_available_dates(item_code)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, precision: int = 0) -> str:
    """Compute ``numerator / denominator`` expressed as a percentage string.

    Args:
        numerator: The part value (floating-point).
        denominator: The whole value – must be non-zero.
        precision: Number of decimal places to keep (default 0 ⇒ round to the
            nearest whole number).

    Returns:
        A percentage string such as ``"18%"`` or ``"18.25%"``.
    """
    return compute_percentage(numerator, denominator, precision)


@_make_tool
def get_previous_year_balance_tool(item_code: str, as_of_date: str) -> float:
    """Return the balance for the same item one calendar year earlier.

    Args:
        item_code: Technical code of the accounting item.
        as_of_date: Reference date in ISO format (``YYYY-MM-DD``).

    Returns:
        The amount (in millions) recorded exactly one year before ``as_of_date``.
    """
    return get_previous_year_balance(item_code, as_of_date)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_item_categories_tool,
    list_items_in_category_tool,
    search_accounting_items_tool,
    get_item_balance_tool,
    list_available_dates_tool,
    compute_percentage_tool,
    get_previous_year_balance_tool,
]

__all__ = ["TOOLS"]