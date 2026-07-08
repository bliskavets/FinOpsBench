from __future__ import annotations

"""tool_proxy.py – exposes the domain-specific helpers as *smolagents* tools.

This file is imported by *agent_runner.py*.  It wraps the primitive helper
functions found in *tools_augmented.py* with the @_make_tool decorator so that
smolagents can recognise and call them.  The public contract provided here –
namely the TOOLS list – must mirror the tools expected in the system-prompt
and elsewhere in the repo.
"""

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_year_labels,
    list_categories,
    get_minimum_lease_amount,
    get_total_minimum_lease_payments,
    get_capital_interest_amount,
    list_misc_expenses,
)

###############################################################################
#                            ──  TOOL WRAPPERS  ──                           #
###############################################################################


@_make_tool
def list_year_labels_tool(minimum_only: bool = True) -> List[str]:
    """Return year/label strings present in the lease-payment schedule.

    Args:
        minimum_only: When *True* (default) only rows that contain *minimum*
            payment amounts are returned.  When *False*, all labels (including
            totals, interest rows, etc.) are listed.

    Returns:
        A list of label strings (e.g. ["2009", "2010", "later years", ...]).
    """

    return list_year_labels(minimum_only)


@_make_tool
def list_categories_tool() -> List[str]:
    """Return the lease categories available in the database.

    Typical return value is ["capital", "operating"].
    """

    return list_categories()


@_make_tool
def get_minimum_lease_amount_tool(year_label: str, category: str) -> Optional[float]:
    """Return the minimum lease payment for a given *year_label* and *category*.

    Args:
        year_label: Schedule row label (e.g. "2009" or "later years").
        category:   Either "operating" or "capital".

    Returns:
        The minimum lease payment (in millions of USD) if present, otherwise
        ``None``.
    """

    return get_minimum_lease_amount(year_label, category)


@_make_tool
def get_total_minimum_lease_payments_tool(component: str = "both") -> float:
    """Return aggregate *total minimum* lease payments.

    Args:
        component: Which component to return – "operating", "capital", or
            "both" (sum of the two).  Default is "both".

    Returns:
        The requested total minimum lease payments (in millions of USD).
    """

    return get_total_minimum_lease_payments(component)


@_make_tool
def get_capital_interest_amount_tool() -> float:
    """Return the amount representing interest for capital leases (distractor)."""

    return get_capital_interest_amount()


@_make_tool
def list_misc_expenses_tool(limit: int = 10) -> List[Dict[str, float]]:
    """Return rows from the *misc_expenses* table (irrelevant distraction).

    Args:
        limit: Maximum number of rows to return (default 10).

    Returns:
        A list of dicts with keys ``label`` and ``amount``.
    """

    return list_misc_expenses(limit)

###############################################################################
#                               PUBLIC EXPORTS                               #
###############################################################################

TOOLS = [
    list_year_labels_tool,
    list_categories_tool,
    get_minimum_lease_amount_tool,
    get_total_minimum_lease_payments_tool,
    get_capital_interest_amount_tool,
    list_misc_expenses_tool,
]
