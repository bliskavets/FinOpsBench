"""tool_proxy.py
=================
Expose the financial-domain helper functions from *tools_augmented.py* as
`smo lagents`-compatible tools so that external runners (e.g. *agent_runner.py*)
can build a `ToolCallingAgent` without depending on *agent.py*.

Every public helper in *tools_augmented.py* is wrapped with the
`@smolagents.tools.tool` decorator which converts the plain Python callable
into a *Tool* object understood by *smolagents*.  The wrappers are extremely
thin – they simply forward all arguments to the underlying implementation –
but they provide the richly-typed docstrings required by the library to build
the JSON schema that gets sent to the LLM.
"""
from __future__ import annotations

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers (actual business logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_lease_period_labels_starting_after,
    lookup_period_id,
    get_lease_component_amount,
    get_total_component_amount,
    get_total_future_base_rent,
    get_base_rent_after_year,
    list_lending_commitments,
    get_tax_escalation_for_period,
)

###############################################################################
# Core wrappers – required to solve the primary question
###############################################################################


@_make_tool
def get_lease_period_labels_starting_after_tool(year: int) -> List[str]:
    """Return the textual labels of every lease period that starts **after** the
    specified calendar year.

    Args:
        year: Calendar year used as the lower bound (exclusive).
    Returns:
        A list of period labels (e.g., ["2023 - thereafter"]).
    """
    return get_lease_period_labels_starting_after(year)


@_make_tool
def lookup_period_id_tool(period_label: str) -> int:
    """Translate a human-readable period *label* into its numeric primary-key ID.

    Args:
        period_label: Textual lease-period label (e.g., "2020").
    Returns:
        Integer `period_id` corresponding to the label.
    """
    return lookup_period_id(period_label)


@_make_tool
def get_lease_component_amount_tool(period_id: int, component_type: str = "base_rent") -> float:
    """Fetch the amount (in millions of USD) for a single lease-payment component.

    Args:
        period_id: Numeric identifier of the lease period (obtain via
            `lookup_period_id_tool`).
        component_type: Component category to retrieve (default: ``"base_rent"``).
    Returns:
        Dollar amount in millions for the requested component and period.
    """
    return get_lease_component_amount(period_id, component_type)


@_make_tool
def get_total_component_amount_tool(component_type: str = "base_rent") -> float:
    """Aggregate *component_type* across **all** periods and return the total.

    Args:
        component_type: Component category to sum (e.g., ``"base_rent"``).
    Returns:
        Total amount in millions of USD.
    """
    return get_total_component_amount(component_type)


@_make_tool
def get_total_future_base_rent_tool() -> float:
    """Return the grand-total future minimum rental payments (base rent only).

    Args:
    Returns:
        The total base-rent obligation in millions of USD.
    """
    return get_total_future_base_rent()


@_make_tool
def get_base_rent_after_year_tool(year: int) -> float:
    """Sum the base-rent (in millions) for all periods starting strictly *after* `year`.

    Args:
        year: Calendar year threshold.
    Returns:
        Total base-rent amount (millions of USD) for qualifying periods.
    """
    return get_base_rent_after_year(year)

###############################################################################
# Supplementary / distractor wrappers – *not* necessary for optimal solution
###############################################################################


@_make_tool
def list_lending_commitments_tool() -> List[Tuple]:
    """Return the rows of the `lending_commitments` table (irrelevant to task).

    Args:
    Returns:
        A list of tuples, each representing a row in the table.
    """
    return list_lending_commitments()


@_make_tool
def get_tax_escalation_for_period_tool(period_label: str) -> Optional[float]:
    """Retrieve the tax-escalation amount (in millions) for a specified period.

    Args:
        period_label: Lease-period label (e.g., "2021").
    Returns:
        Escalation amount in millions, or ``None`` if the component is absent.
    """
    return get_tax_escalation_for_period(period_label)


# ---------------------------------------------------------------------------
# Export the list expected by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    get_lease_period_labels_starting_after_tool,
    lookup_period_id_tool,
    get_lease_component_amount_tool,
    get_total_component_amount_tool,
    get_total_future_base_rent_tool,
    get_base_rent_after_year_tool,
    # Distractors
    list_lending_commitments_tool,
    get_tax_escalation_for_period_tool,
]
