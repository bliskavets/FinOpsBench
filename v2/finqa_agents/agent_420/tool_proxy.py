from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented-finance helper functions as *smolagents* tools so that
`agent_runner.py` can import a uniform `TOOLS` list.

The wrappers **only forward** to the real implementations that live in
`tools_augmented.py`; they add rich doc-strings so that *smolagents* can
build accurate JSON schemas for every callable.
"""

from typing import List

from tools_augmented import (
    list_available_lease_types,
    get_lease_type_id,
    get_expense_for_lease_type,
    list_facilities_by_lease_type,
    get_facility_id_by_name,
    get_facility_gross_cost,
    get_facility_gross_cost_by_name,
    compute_percentage,
    get_department_overhead,  # decoy – not needed to solve the task
)

# ---------------------------------------------------------------------------
# Optional dependency handling (same pattern as in agent.py)
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – the evaluation env provides smolagents

    def _make_tool(func):  # type: ignore
        """Fallback no-op decorator if *smolagents* is missing during import."""

        return func

# ---------------------------------------------------------------------------
# 🛠️  Tool wrappers with *complete* doc-strings (Google style)
# ---------------------------------------------------------------------------


@_make_tool
def list_available_lease_types_tool() -> List[str]:
    """Return every lease-type name stored in the synthetic database.

    Returns:
        List[str]: Ordered list containing labels such as ``"capital"`` and
        ``"operating"``.
    """

    return list_available_lease_types()


@_make_tool
def get_lease_type_id_tool(lease_type_name: str) -> int:
    """Translate a lease-type *name* into its numeric identifier.

    Args:
        lease_type_name: Human-readable lease-type label (e.g. ``"operating"``).

    Returns:
        int: Primary-key value that the database uses for the given lease type.
    """

    return get_lease_type_id(lease_type_name)


@_make_tool
def get_expense_for_lease_type_tool(lease_type_id: int, year: int) -> float:
    """Fetch the annual lease expense for a specific lease type and year.

    Args:
        lease_type_id: Numeric ID obtained via ``get_lease_type_id_tool``.
        year: Fiscal year (e.g. ``2015``).

    Returns:
        float: Expense in USD *millions* for the requested combination.
    """

    return get_expense_for_lease_type(lease_type_id, year)


@_make_tool
def list_facilities_by_lease_type_tool(lease_type_id: int) -> List[str]:
    """List facility names that belong to the supplied lease type.

    Args:
        lease_type_id: Numeric identifier of a lease type.

    Returns:
        List[str]: Alphabetically-ordered facility names associated with that
        lease type.
    """

    return list_facilities_by_lease_type(lease_type_id)


@_make_tool
def get_facility_id_by_name_tool(facility_name: str) -> int:
    """Resolve a facility name into its internal ``facility_id``.

    Args:
        facility_name: Exact (case-insensitive) facility label.

    Returns:
        int: Primary-key value that uniquely identifies the facility.
    """

    return get_facility_id_by_name(facility_name)


@_make_tool
def get_facility_gross_cost_tool(facility_id: int, year: int) -> float:
    """Return the gross cost recorded for a facility in a given fiscal year.

    Args:
        facility_id: Numeric ID of the facility.
        year: Fiscal year to query.

    Returns:
        float: Gross cost measured in USD *millions*.
    """

    return get_facility_gross_cost(facility_id, year)


@_make_tool
def get_facility_gross_cost_by_name_tool(facility_name: str, year: int) -> float:
    """Convenience wrapper that combines name lookup and gross-cost retrieval.

    Args:
        facility_name: Facility label (case-insensitive).
        year: Fiscal year to query.

    Returns:
        float: Gross cost for the specified facility and year (USD millions).
    """

    return get_facility_gross_cost_by_name(facility_name, year)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Compute ``(numerator / denominator) × 100`` and round the result.

    Args:
        numerator: Dividend of the percentage equation.
        denominator: Divisor of the percentage equation. Must not be zero.
        decimals: Number of decimal places to round to (default ``1``).

    Returns:
        float: Percentage value rounded to the requested precision.
    """

    return compute_percentage(numerator, denominator, decimals)


@_make_tool
def get_department_overhead_tool(dept_id: int, year: int) -> float:
    """Return departmental overhead cost – *decoy tool* not needed for the QA.

    Args:
        dept_id: Department identifier.
        year: Fiscal year.

    Returns:
        float: Overhead in USD millions.
    """

    return get_department_overhead(dept_id, year)


# ---------------------------------------------------------------------------
# Public export – list of all callable tools
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_lease_types_tool,
    get_lease_type_id_tool,
    get_expense_for_lease_type_tool,
    list_facilities_by_lease_type_tool,
    get_facility_id_by_name_tool,
    get_facility_gross_cost_tool,
    get_facility_gross_cost_by_name_tool,
    compute_percentage_tool,
    get_department_overhead_tool,  # decoy
]