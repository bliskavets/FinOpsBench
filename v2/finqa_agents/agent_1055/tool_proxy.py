from __future__ import annotations

"""tool_proxy.py
This module exposes the tool wrappers that *smolagents* needs.  Each wrapper
is a thin layer around one of the business-logic helpers defined in
``tools_augmented.py``.  We add doc-strings that follow Google style so that
smolagents can automatically derive the argument schema.

The public contract expected by ``agent_runner.py`` is a module-level variable
``TOOLS`` – a list containing **all** tool callables that the agent may use.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers (actual business logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_lease_categories,
    list_obligations_for_category,
    get_total_obligations_for_category,
    list_footnote_items_for_category,
    get_footnote_amount,
    list_operating_lease_footnotes,
)

# ---------------------------------------------------------------------------
# Tool wrappers
# ---------------------------------------------------------------------------


@_make_tool
def list_lease_categories_tool() -> List[str]:
    """Return every lease-category name present in the database.

    Returns:
        A list with the (case-sensitive) category names, e.g.
        ``["capital", "operating", "short-term", "finance"]``.
    """
    return list_lease_categories()


@_make_tool
def list_obligations_for_category_tool(category_name: str) -> List[Tuple[str, int]]:
    """Return undiscounted minimum payments for a given lease category.

    Args:
        category_name: The lease category whose obligations should be
            retrieved (for example ``"capital"``).

    Returns:
        A list of tuples ``(year_bucket, amount_mil)`` ordered by
        ``year_bucket``; ``amount_mil`` is an ``int`` (USD millions).
    """
    return list_obligations_for_category(category_name)


@_make_tool
def get_total_obligations_for_category_tool(category_name: str) -> int:
    """Return the *total* undiscounted minimum payments for a lease category.

    Args:
        category_name: Lease category to aggregate (e.g. ``"capital"``).

    Returns:
        Total payments in millions of USD.
    """
    return get_total_obligations_for_category(category_name)


@_make_tool
def list_footnote_items_for_category_tool(category_name: str) -> List[str]:
    """List foot-note identifiers associated with *every* row in a category.

    Args:
        category_name: Lease category whose foot-notes should be examined.

    Returns:
        A list of symbolic identifiers, such as
        ``["assets_under_construction_2008"]``.  The list can be empty.
    """
    return list_footnote_items_for_category(category_name)


@_make_tool
def get_footnote_amount_tool(item: str) -> Optional[int]:
    """Return the numeric amount (in millions) that belongs to a foot-note.

    Args:
        item: Foot-note identifier obtained via one of the *list* functions.

    Returns:
        The amount in millions of USD if the identifier exists, otherwise
        ``None``.
    """
    return get_footnote_amount(item)


@_make_tool
def list_operating_lease_footnotes_tool() -> List[Tuple[str, int]]:
    """Convenience helper returning foot-notes tied to the *operating* category.

    This is mostly a distraction for the agent – it is **not** required to
    compute the benchmark answer but is exposed to resemble a realistic API.

    Returns:
        A list of tuples ``(item_identifier, amount_mil)``.
    """
    return list_operating_lease_footnotes()


# ---------------------------------------------------------------------------
# Public tool registry expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_lease_categories_tool,
    list_obligations_for_category_tool,
    get_total_obligations_for_category_tool,
    list_footnote_items_for_category_tool,
    get_footnote_amount_tool,
    list_operating_lease_footnotes_tool,
]
