"""tool_proxy.py

This file exposes the domain-specific helper functions from *tools_augmented.py*
as **smolagents**-compatible tools so that *agent_runner.py* can import and use
them.  Each wrapper adds a rich docstring that satisfies the JSON-schema
extraction requirements imposed by the `@_make_tool` decorator.
"""
from __future__ import annotations

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_company_ids_by_role,
    describe_company,
    get_outstanding_surety_bond,
    total_surety_bonds_for_role,
    get_letters_of_credit,
    round_down_to_nearest_50,
    calculate_ratio,
)

###############################################################################
#                            Tool-wrapper layer                               #
###############################################################################


@_make_tool
def list_company_ids_by_role_tool(role: str) -> List[int]:
    """Return every *company_id* whose **role** equals *role*.

    Args:
        role: Role label stored in the ``companies`` table – e.g. ``"investee"``
              or ``"parent"``.

    Returns:
        A list of integer company-ID values that match the requested role.
    """

    return list_company_ids_by_role(role)


@_make_tool
def describe_company_tool(company_id: int) -> str:
    """Return a human-readable description (name + role) for *company_id*.

    Args:
        company_id: Primary-key value from the ``companies`` table.

    Returns:
        A string like ``"GreenField Surety Co. (investee)"``.
    """

    return describe_company(company_id)


@_make_tool
def get_outstanding_surety_bond_tool(company_id: int, year: int) -> float:
    """Return outstanding surety-bond amount (USD millions) for one company.

    Args:
        company_id: ID of the company of interest.
        year: Calendar year (e.g. ``2010``).

    Returns:
        Outstanding surety-bond balance expressed in millions of USD.
    """

    return get_outstanding_surety_bond(company_id, year)


@_make_tool
def total_surety_bonds_for_role_tool(role: str, year: int) -> float:
    """Aggregate surety-bond balances across **all** companies that share *role*.

    Args:
        role: Role label such as ``"investee"`` or ``"parent"``.
        year: Year whose balances should be aggregated.

    Returns:
        Sum of outstanding surety-bond amounts (USD millions) for the role.
    """

    return total_surety_bonds_for_role(role, year)


@_make_tool
def get_letters_of_credit_tool(year: int) -> float:
    """Return letters-of-credit amount (USD millions) outstanding in *year*.

    Args:
        year: Calendar year of interest.

    Returns:
        Letters-of-credit balance expressed in millions of USD.
    """

    return get_letters_of_credit(year)


@_make_tool
def round_down_to_nearest_50_tool(amount: float) -> float:
    """Round *amount* **down** to the nearest 50-million increment.

    Args:
        amount: Dollar amount (in millions) to be rounded.

    Returns:
        The rounded amount (in millions) after applying the 50-million bucket
        convention.
    """

    return round_down_to_nearest_50(amount)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute *(numerator / denominator)* rounded to *decimals* places.

    Args:
        numerator: Value for the numerator.
        denominator: Value for the denominator (must be non-zero).
        decimals: Number of decimal places to round the result to (default ``2``).

    Returns:
        The rounded ratio.
    """

    return calculate_ratio(numerator, denominator, decimals)

###############################################################################
#                        Registry consumed by agent_runner                    #
###############################################################################

TOOLS = [
    list_company_ids_by_role_tool,
    describe_company_tool,
    get_outstanding_surety_bond_tool,
    total_surety_bonds_for_role_tool,
    get_letters_of_credit_tool,  # distractor – agent may or may not use
    round_down_to_nearest_50_tool,
    calculate_ratio_tool,
]
