from __future__ import annotations

"""tool_proxy.py
A very thin shim that exposes the helper-functions inside *tools_augmented.py*
as *smolagents*-compatible tools.  Each wrapper is decorated with
`@smolagents.tools.tool`, and every docstring fully documents **all** function
arguments so that *smolagents* can auto-generate a JSON schema without error.
"""

from typing import List, Dict, Any, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_balance_on,
    get_beginning_balance_2012,
    list_all_movement_types,
    list_movements_by_type,
    total_amount_for_movement_type,
    get_total_adjustments,
    compute_percentage,
    list_open_insurance_claims,
    list_active_lawsuits,
)

###############################################################################
# Wrapper functions – each decorated so that *smolagents* sees a Tool object
###############################################################################


@_make_tool
def get_balance_on_tool(date_iso: str) -> float:  # noqa: D401
    """Return the accrual balance (in thousands USD) recorded on *date_iso*.

    Args:
        date_iso: Calendar date in ISO format (``YYYY-MM-DD``) – e.g.
            ``"2012-05-31"``.

    Returns:
        Positive float representing the accrual balance on the given date.
    """
    return get_balance_on(date_iso)


@_make_tool
def get_beginning_balance_2012_tool() -> float:  # noqa: D401
    """Return the opening accrual balance reported on 2012-05-31."""

    return get_beginning_balance_2012()


@_make_tool
def list_all_movement_types_tool() -> List[str]:  # noqa: D401
    """List every movement-type label present in the database.

    Returns:
        A list such as ``["adjustment", "payment", ...]`` sorted alphabetically.
    """

    return list_all_movement_types()


@_make_tool
def list_movements_by_type_tool(type_name: str) -> List[Dict[str, Any]]:  # noqa: D401
    """Return every movement row that belongs to *type_name*.

    Args:
        type_name: Movement-type label (for example ``"adjustment"`` or
            ``"payment"``).

    Returns:
        A list of dictionaries, one per row, with keys:
        ``movement_date`` (str), ``amount`` (float) and ``description`` (str).
    """

    return list_movements_by_type(type_name)


@_make_tool
def total_amount_for_movement_type_tool(
    type_name: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> float:  # noqa: D401
    """Sum the *amount* column for a chosen movement category.

    Args:
        type_name: Label of the movement type to aggregate (e.g. ``"adjustment"``).
        start_date: Inclusive lower bound for ``movement_date`` in ISO format
            (``YYYY-MM-DD``).  If ``None`` all earlier dates are included.
        end_date: Inclusive upper bound for ``movement_date`` in ISO format.  If
            ``None`` all later dates are included.

    Returns:
        Float representing the total amount (thousands USD).  A negative value
        indicates a decrease to the accrual; a positive value indicates an
        increase.
    """

    return total_amount_for_movement_type(type_name, start_date, end_date)


@_make_tool
def get_total_adjustments_tool() -> float:  # noqa: D401
    """Return the cumulative amount for all rows classified as ``adjustment``."""

    return get_total_adjustments()


@_make_tool
def compute_percentage_tool(
    numerator: float,
    denominator: float,
    decimal_places: int = 1,
) -> float:  # noqa: D401
    """Compute ``|numerator| / |denominator| × 100`` rounded as requested.

    Args:
        numerator: Value whose share of *denominator* is to be expressed.
        denominator: Base value against which the portion is measured.
        decimal_places: Digits to retain after the decimal point (default 1).

    Returns:
        Float percentage rounded to the specified precision.
    """

    return compute_percentage(numerator, denominator, decimal_places)


# ------------------  Distractor / auxiliary wrappers  -----------------------


@_make_tool
def list_open_insurance_claims_tool() -> List[Dict[str, Any]]:  # noqa: D401
    """Return metadata about open insurance claims (not required for the task)."""

    return list_open_insurance_claims()


@_make_tool
def list_active_lawsuits_tool() -> List[str]:  # noqa: D401
    """Return captions of lawsuits that are *not* dismissed (pure distraction)."""

    return list_active_lawsuits()


###############################################################################
# Aggregate into the TOOLS list expected by *agent_runner.py*
###############################################################################

TOOLS = [
    get_balance_on_tool,
    get_beginning_balance_2012_tool,
    list_all_movement_types_tool,
    list_movements_by_type_tool,
    total_amount_for_movement_type_tool,
    get_total_adjustments_tool,
    compute_percentage_tool,
    list_open_insurance_claims_tool,
    list_active_lawsuits_tool,
]
