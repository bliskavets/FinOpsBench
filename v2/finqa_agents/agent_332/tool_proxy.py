from __future__ import annotations

"""tool_proxy.py

This module exposes the helper functions defined in *tools_augmented.py* as
*smolagents*-compatible tools.  Each wrapper merely forwards the call to the
real implementation but includes a Google-style docstring so that `smolagents`
can auto-generate the JSON schemas it needs.
"""

from typing import List, Tuple

# ---------------------------------------------------------------------------
# Business-logic helpers (actual work happens here)                          
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_accruals,
    list_accruals_by_category,
    get_accrual_description,
    list_activity_labels_for_accrual,
    get_activity_amount,
    list_cash_payments,
    get_total_cash_paid,
    get_random_legal_reserve_snapshot,
)

# ---------------------------------------------------------------------------
# Decorator that registers a function as a *smolagents* tool.                
# Gracefully degrade if the library is missing (e.g., during local tests).   
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except Exception:  # pragma: no cover – fallback when smolagents unavailable

    def _make_tool(fn):  # type: ignore
        return fn

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def list_all_accruals_tool() -> List[Tuple[int, str, str]]:
    """Return basic information for *all* accruals.

    Returns:
        List[Tuple[int, str, str]]: A list where each element is
        ``(accrual_id, description, category)``.
    """

    return list_all_accruals()


@_make_tool
def list_accruals_by_category_tool(category: str) -> List[Tuple[int, str]]:
    """Return accruals whose *category* exactly matches the argument.

    Args:
        category (str): Category name (e.g., "fraud", "legal").

    Returns:
        List[Tuple[int, str]]: A list of ``(accrual_id, description)`` pairs.
    """

    return list_accruals_by_category(category)


@_make_tool
def get_accrual_description_tool(accrual_id: int) -> str:
    """Fetch the textual description for the given accrual.

    Args:
        accrual_id (int): Primary-key identifier of the accrual.

    Returns:
        str: The description stored in the database.
    """

    return get_accrual_description(accrual_id)


@_make_tool
def list_activity_labels_for_accrual_tool(accrual_id: int) -> List[str]:
    """Return all distinct activity labels associated with an accrual.

    Args:
        accrual_id (int): Identifier of the accrual.

    Returns:
        List[str]: Activity labels such as "balance at may 31 2012",
        "adjustments", etc.
    """

    return list_activity_labels_for_accrual(accrual_id)


@_make_tool
def get_activity_amount_tool(accrual_id: int, label: str) -> int:
    """Return the *amount* recorded for a specific activity label.

    Args:
        accrual_id (int): Identifier of the accrual.
        label (str): Exact label text (case-insensitive).

    Returns:
        int: Signed amount (thousands of USD).
    """

    return get_activity_amount(accrual_id, label)


@_make_tool
def list_cash_payments_tool(accrual_id: int) -> List[int]:
    """List every individual cash-payment amount for the accrual.

    Args:
        accrual_id (int): Identifier of the accrual.

    Returns:
        List[int]: Negative numbers represent cash out-flows.
    """

    return list_cash_payments(accrual_id)


@_make_tool
def get_total_cash_paid_tool(accrual_id: int) -> int:
    """Return the total cash paid against an accrual.

    Args:
        accrual_id (int): Identifier of the accrual.

    Returns:
        int: Sum of payment amounts (negative for net out-flow).
    """

    return get_total_cash_paid(accrual_id)


@_make_tool
def get_random_legal_reserve_snapshot_tool() -> Tuple[str, int]:
    """Return a random legal-reserve description with its ending balance.

    Returns:
        Tuple[str, int]: ``(description, ending_balance)`` – primarily a decoy
        tool included for completeness.
    """

    return get_random_legal_reserve_snapshot()

###############################################################################
# Export list                                                                 #
###############################################################################

TOOLS = [
    list_all_accruals_tool,
    list_accruals_by_category_tool,
    get_accrual_description_tool,
    list_activity_labels_for_accrual_tool,
    get_activity_amount_tool,
    list_cash_payments_tool,
    get_total_cash_paid_tool,
    get_random_legal_reserve_snapshot_tool,
]

__all__ = ["TOOLS"]