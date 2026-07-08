from __future__ import annotations

"""tool_proxy.py
-----------------
Expose the augmented synthetic-finance helpers to *smolagents* by wrapping each
function from ``tools_augmented.py`` with the ``@smolagents.tools.tool``
decorator.  The list ``TOOLS`` is what the external ``agent_runner.py`` imports
and passes to its ``ToolCallingAgent``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw helper functions that actually talk to the SQLite database.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_lease_types,
    get_lease_ids_by_type,
    get_lease_description,
    get_commitment_amount,
    get_commitment_amounts_for_years,
    compute_average,
    get_total_operating_commitment_by_year,
)

# ---------------------------------------------------------------------------
# Wrapper functions – **each** must be decorated with @_make_tool so that
# *smolagents* can discover it and auto-generate a JSON schema.
# ---------------------------------------------------------------------------


@_make_tool
def list_lease_types_tool() -> List[str]:
    """Return every lease-type name present in the synthetic database.

    Returns:
        List[str]: Alphabetically sorted list of lease-type names, e.g.
            ``["operating_premises", "commodities", ...]``.
    """

    return list_lease_types()


@_make_tool
def get_lease_ids_by_type_tool(lease_type_name: str) -> List[int]:
    """Return the IDs of all leases belonging to *lease_type_name*.

    Args:
        lease_type_name (str): Name of the lease type (for example
            ``"operating_premises"``).

    Returns:
        List[int]: Ordered list of lease IDs of the requested type.
    """

    return get_lease_ids_by_type(lease_type_name)


@_make_tool
def get_lease_description_tool(lease_id: int) -> str:
    """Return the descriptive text for the given *lease_id*.

    Args:
        lease_id (int): Primary-key identifier of the lease.

    Returns:
        str: Human-readable description.
    """

    return get_lease_description(lease_id)


@_make_tool
def get_commitment_amount_tool(lease_id: int, fiscal_year: str) -> float:
    """Return the commitment amount (USD, *millions*) for one lease & year.

    Args:
        lease_id (int): Identifier of the lease.
        fiscal_year (str): Fiscal year (e.g. ``"2014"`` or ``"thereafter"``).

    Returns:
        float: Commitment amount in millions of USD.
    """

    return get_commitment_amount(lease_id, fiscal_year)


@_make_tool
def get_commitment_amounts_for_years_tool(lease_id: int, years: List[str]) -> List[float]:
    """Return commitment amounts for multiple *years* for one lease.

    Args:
        lease_id (int): Lease identifier.
        years (List[str]): Sequence of fiscal years in desired order.

    Returns:
        List[float]: Commitment amounts (USD millions) corresponding to *years*.
    """

    return get_commitment_amounts_for_years(lease_id, years)


@_make_tool
def compute_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of *numbers*.

    Args:
        numbers (List[float]): List of numeric values.

    Returns:
        float: Arithmetic mean of the supplied numbers.
    """

    return compute_average(numbers)


@_make_tool
def get_total_operating_commitment_by_year_tool(fiscal_year: str) -> float:
    """Return the *total* operating-premises commitment across **all** operating leases
    for the specified *fiscal_year*.

    Args:
        fiscal_year (str): Fiscal year, e.g. ``"2015"``.

    Returns:
        float: Aggregated commitment (USD millions).
    """

    return get_total_operating_commitment_by_year(fiscal_year)


# ---------------------------------------------------------------------------
# Public list imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_lease_types_tool,
    get_lease_ids_by_type_tool,
    get_lease_description_tool,
    get_commitment_amount_tool,
    get_commitment_amounts_for_years_tool,
    compute_average_tool,
    get_total_operating_commitment_by_year_tool,  # optional / distractor
]
