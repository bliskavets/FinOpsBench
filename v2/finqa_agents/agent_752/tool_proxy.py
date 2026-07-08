from __future__ import annotations

"""tool_proxy.py
-----------------------------------------------------------------------
Expose the domain-specific helpers contained in `tools_augmented.py` as
`smolagents`-compatible tools.  Each wrapper is decorated with
`@_make_tool`, carries a complete Google-style *docstring* (so that
*smolagents* can auto-generate a JSON schema) and is collected in the
`TOOLS` list that `agent_runner.py` expects.
-----------------------------------------------------------------------
"""
from typing import List

from tools_augmented import (
    list_all_categories,
    get_category_id,
    list_cash_flow_subtypes,
    get_cash_flow_component,
    sum_cash_flow_category,
    list_misc_payment_fields,
    get_misc_payment,
)

# ---------------------------------------------------------------------------
# smolagents tool decorator — fall back to a no-op when the package is absent
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # pragma: no cover
except ModuleNotFoundError:  # pragma: no cover – keep importable offline

    def _make_tool(fn):  # type: ignore
        """Graceful fallback when *smolagents* is not installed."""
        return fn

###############################################################################
# Thin wrapper functions
###############################################################################


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return every high-level cash-flow *category* stored in the database.

    Args:
        None

    Returns:
        A list of category names (strings) sorted alphabetically.
    """
    return list_all_categories()


@_make_tool
def get_category_id_tool(name: str) -> int:
    """Translate a category *name* to its internal numeric ID.

    Args:
        name: Category name (case-insensitive), e.g. "Operating".

    Returns:
        The integer ID that represents the category inside the SQLite DB.
    """
    return get_category_id(name)


@_make_tool
def list_cash_flow_subtypes_tool(year: int, category_name: str) -> List[str]:
    """List every cash-flow *sub-type* recorded for a given year & category.

    Args:
        year: Fiscal year to query (e.g., 2016).
        category_name: Category label such as "Investing" (case-insensitive).

    Returns:
        A list of sub-type strings, ordered alphabetically.
    """
    return list_cash_flow_subtypes(year, category_name)


@_make_tool
def get_cash_flow_component_tool(year: int, category_name: str, sub_type: str) -> float:
    """Return the amount (in millions) for one cash-flow *detail* line.

    Args:
        year: Fiscal year to query (e.g., 2016).
        category_name: High-level category (e.g., "Financing").
        sub_type: Specific sub-type within the category (e.g., "CapEx").

    Returns:
        The signed amount (float, millions of USD) for that detail row.
    """
    return get_cash_flow_component(year, category_name, sub_type)


@_make_tool
def sum_cash_flow_category_tool(year: int, category_name: str) -> float:
    """Aggregate *all* detail rows of a category and return the total amount.

    Args:
        year: Fiscal year to query.
        category_name: Category label whose rows should be summed.

    Returns:
        The signed total (float, millions of USD) for the requested section.
    """
    return sum_cash_flow_category(year, category_name)


@_make_tool
def list_misc_payment_fields_tool() -> List[str]:
    """Return the names of all miscellaneous (non-cash-flow) payment fields.

    Args:
        None

    Returns:
        A list of field names available in the `miscellaneous_payments` table.
    """
    return list_misc_payment_fields()


@_make_tool
def get_misc_payment_tool(year: int, field: str) -> float:
    """Return the amount (in millions) for a miscellaneous payment *field*.

    Args:
        year: Fiscal year to query.
        field: One of the field names returned by `list_misc_payment_fields()`.

    Returns:
        The amount (float, millions of USD) stored for the given field & year.
    """
    return get_misc_payment(year, field)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_all_categories_tool,
    get_category_id_tool,
    list_cash_flow_subtypes_tool,
    get_cash_flow_component_tool,
    sum_cash_flow_category_tool,
    list_misc_payment_fields_tool,
    get_misc_payment_tool,
]
