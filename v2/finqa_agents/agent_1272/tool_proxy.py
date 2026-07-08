from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the *actual* business-logic helpers from ``tools_augmented.py`` as
smolagents-compatible tools so that ``agent_runner.py`` can import a single
``TOOLS`` list and pass it straight to the LLM agent.

The wrappers below are intentionally *thin*: each simply calls through to the
underlying function while preserving rich type annotations and helpful
doc-strings that will be visible to the language model at run-time.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that we want to expose
# ---------------------------------------------------------------------------
from tools_augmented import (
    explain_lease_payment_kinds,
    get_interest_payment,
    get_operator_total_minimum_payments,
    get_yearly_minimum_payment,
    list_satellites_by_operator,
    list_year_buckets_for_satellite,
)

###############################################################################
# Thin wrappers – decorated with @_make_tool so that *smolagents* recognises
# them as tool objects.  We keep the function names descriptive and stable so
# that any planning logic (hand-written or LLM-generated) can reference them
# deterministically.
###############################################################################

@_make_tool
def list_satellites_by_operator_tool(operator: str) -> List[Dict[str, Any]]:
    """Return all satellites whose *operator* matches the supplied name.

    Args:
        operator: Company / lessee name (case-insensitive).
    Returns:
        A list of dicts – each with keys ``id`` (int) and ``name`` (str).
    """
    return list_satellites_by_operator(operator)


@_make_tool
def get_yearly_minimum_payment_tool(satellite_id: int, year_bucket: str) -> float:
    """Fetch the *minimum* lease payment (thousands USD) for one satellite & year.

    Args:
        satellite_id: Primary-key identifier from the ``satellites`` table.
        year_bucket : Calendar year or period bucket label (e.g. "2019").
    Returns:
        Payment amount as a float (in thousands of USD).
    """
    return get_yearly_minimum_payment(satellite_id, year_bucket)


@_make_tool
def list_year_buckets_for_satellite_tool(satellite_id: int) -> List[str]:
    """List all year-/period buckets that exist for the given satellite.

    Args:
        satellite_id: Satellite identifier.
    Returns:
        List of bucket labels (strings).
    """
    return list_year_buckets_for_satellite(satellite_id)


@_make_tool
def get_operator_total_minimum_payments_tool(operator: str) -> float:
    """Return the disclosed *aggregate* future minimum payments for an operator.

    Args:
        operator: Company / lessee name (case-insensitive).
    Returns:
        Aggregate amount as a float (thousands USD).
    """
    return get_operator_total_minimum_payments(operator)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal solution
# ---------------------------------------------------------------------------

@_make_tool
def get_interest_payment_tool(satellite_id: int, year_bucket: str) -> Optional[float]:
    """Retrieve the *interest* component of the lease-payment schedule (if any).

    Args:
        satellite_id: Satellite identifier.
        year_bucket : Year / period bucket label.
    Returns:
        The interest payment as float, or ``None`` if absent.
    """
    return get_interest_payment(satellite_id, year_bucket)


@_make_tool
def explain_lease_payment_kinds_tool() -> str:
    """Explain the difference between 'minimum' and 'interest' lease payments."""
    return explain_lease_payment_kinds()


# ---------------------------------------------------------------------------
# Public list consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_satellites_by_operator_tool,
    get_yearly_minimum_payment_tool,
    list_year_buckets_for_satellite_tool,
    get_operator_total_minimum_payments_tool,
    get_interest_payment_tool,
    explain_lease_payment_kinds_tool,
]
