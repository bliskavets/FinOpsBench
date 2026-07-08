from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the exact same callable tools that exist in *tools_augmented.py* but
wrapped with Hugging-Face **smolagents** `@tool` decorator so that
`agent_runner.py` can import a single list named `TOOLS`.

Nothing else should be imported from this module – users are expected to write
their own reasoning logic while relying on these ready-made tools.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level functions that actually do the work ---------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plans,
    list_plan_aliases,
    resolve_plan_alias,
    get_canonical_name,
    get_plan_type,
    list_obligation_years,
    get_obligation_amount,
    compute_percentage_change,
    get_contribution_amount,
    list_lease_locations,
    get_annual_rent,
)

###############################################################################
# Wrapper helpers – the @tool decorator turns each plain function into a
# smol-agents Tool object whose signature & docstring define the JSON schema.
###############################################################################


@_make_tool
def list_all_plans_tool() -> List[Tuple[int, str]]:
    """Return a list of every registered benefit/lease plan.

    Returns:
        A list of tuples where each tuple contains:
            • plan_id (int): Internal identifier.
            • canonical_name (str): Formal name of the plan.
    """

    return list_all_plans()


@_make_tool
def list_plan_aliases_tool(plan_id: int) -> List[str]:
    """List all textual aliases belonging to the plan.

    Args:
        plan_id: Internal numeric identifier of the plan.

    Returns:
        A list of alias strings.
    """

    return list_plan_aliases(plan_id)


@_make_tool
def resolve_plan_alias_tool(alias: str) -> Optional[int]:
    """Translate a human-friendly alias into the internal *plan_id*.

    Args:
        alias: Alias to resolve (case-insensitive).

    Returns:
        plan_id if found; otherwise *None*.
    """

    return resolve_plan_alias(alias)


@_make_tool
def get_canonical_name_tool(plan_id: int) -> str:
    """Fetch the canonical (official) plan name.

    Args:
        plan_id: Internal identifier.

    Returns:
        Canonical name string.
    """

    return get_canonical_name(plan_id)


@_make_tool
def get_plan_type_tool(plan_id: int) -> str:
    """Return the plan category (e.g. pension, savings, lease).

    Args:
        plan_id: Internal identifier.

    Returns:
        Category string.
    """

    return get_plan_type(plan_id)


@_make_tool
def list_obligation_years_tool(plan_id: int) -> List[int]:
    """Return fiscal years that carry obligation data for the plan.

    Args:
        plan_id: Internal identifier.

    Returns:
        Sorted list of 4-digit years.
    """

    return list_obligation_years(plan_id)


@_make_tool
def get_obligation_amount_tool(plan_id: int, year: int) -> float:
    """Retrieve the obligation amount for a given year.

    Args:
        plan_id: Internal identifier.
        year: Four-digit fiscal year.

    Returns:
        Obligation amount in *millions* of USD.
    """

    return get_obligation_amount(plan_id, year)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float, precision: int = 1) -> str:
    """Compute formatted percentage change *old_value → new_value*.

    Args:
        new_value: More recent value.
        old_value: Baseline value.
        precision: Number of decimal places in the result.

    Returns:
        A string like "5.1%".
    """

    return compute_percentage_change(new_value, old_value, precision)


###############################################################################
# Extra / decoy utilities – provided for completeness ------------------------
###############################################################################


@_make_tool
def get_contribution_amount_tool(plan_id: int, year: int) -> float:
    """Return contribution amount (noise utility).

    Args:
        plan_id: Internal identifier.
        year: Four-digit fiscal year.

    Returns:
        Contribution amount in millions of USD.
    """

    return get_contribution_amount(plan_id, year)


@_make_tool
def list_lease_locations_tool() -> List[str]:
    """Return all lease locations on record (irrelevant to core task)."""

    return list_lease_locations()


@_make_tool
def get_annual_rent_tool(location: str) -> float:
    """Return the annual rent for a given lease location.

    Args:
        location: Case-insensitive location name.

    Returns:
        Rent amount in millions of USD.
    """

    return get_annual_rent(location)


# ---------------------------------------------------------------------------
# Public export expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    # Essential pathway tools
    list_all_plans_tool,
    list_plan_aliases_tool,
    resolve_plan_alias_tool,
    get_canonical_name_tool,
    get_plan_type_tool,
    list_obligation_years_tool,
    get_obligation_amount_tool,
    compute_percentage_change_tool,
    # Noise / supplementary tools
    get_contribution_amount_tool,
    list_lease_locations_tool,
    get_annual_rent_tool,
]
