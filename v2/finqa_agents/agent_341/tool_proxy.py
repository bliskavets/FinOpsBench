"""tool_proxy.py

Adapter layer that wraps the helper functions in ``tools_augmented.py`` with
`@_make_tool` so that *smolagents* can introspect their signatures and
behaviour.  The runner script merely imports the list ``TOOLS`` exposed at the
bottom of this file.
"""
from __future__ import annotations

from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# Domain-specific helpers (actual business logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    list_periods,
    get_amount_for_category_period,
    filter_categories_by_kind,
    get_debt_issuances,
)

# `smolagents` decorator that transforms a normal Python function into a Tool
from smolagents.tools import tool as _make_tool  # type: ignore

###############################################################################
#                                  TOOLS                                      #
###############################################################################

@_make_tool
def list_categories_tool() -> List[Dict[str, Any]]:
    """Return every contractual-obligation category in the database.

    Returns:
        List[Dict[str, Any]]: Each element contains the keys ``id``, ``name``
        and ``kind``.
    """
    return list_categories()


@_make_tool
def list_periods_tool() -> List[Dict[str, Any]]:
    """Return the timing buckets that appear in the disclosure table.

    Returns:
        List[Dict[str, Any]]: Each element contains ``id``, ``label``,
        ``start_year`` and ``end_year``.
    """
    return list_periods()


@_make_tool
def get_amount_for_category_period_tool(category_id: int, period_id: int) -> float:
    """Return the dollar amount (in millions) for a specific table cell.

    Args:
        category_id (int): Primary-key identifier obtained from
            :pyfunc:`list_categories_tool`.
        period_id (int): Primary-key identifier obtained from
            :pyfunc:`list_periods_tool`.

    Returns:
        float: Amount (millions of USD) stored at the ``<category, period>``
        intersection.
    """
    return get_amount_for_category_period(category_id, period_id)


@_make_tool
def filter_categories_by_kind_tool(kind: str) -> List[Dict[str, Any]]:
    """Filter categories whose ``kind`` column matches the supplied string.

    Args:
        kind (str): Filter criterion, e.g. ``"debt"`` or ``"interest"``.

    Returns:
        List[Dict[str, Any]]: Each element contains ``id`` and ``name`` for the
        matching rows.
    """
    return filter_categories_by_kind(kind)


@_make_tool
def get_debt_issuances_tool(limit: int = 10) -> List[Dict[str, Any]]:
    """Return (distractor) recent debt-issuance records.

    Args:
        limit (int, optional): Maximum number of rows to return. Defaults to 10.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``issue_date``, ``principal``,
        ``coupon_rate`` and ``maturity_year``.
    """
    return get_debt_issuances(limit)

###############################################################################
# Public list consumed by ``agent_runner.py``                                 #
###############################################################################

TOOLS = [
    list_categories_tool,
    list_periods_tool,
    get_amount_for_category_period_tool,
    filter_categories_by_kind_tool,
    get_debt_issuances_tool,
]
