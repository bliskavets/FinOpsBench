from __future__ import annotations

"""tool_proxy.py

This file exposes the domain-specific helper functions defined in
`tools_augmented.py` as *smolagents* compatible tools.  Each function is
wrapped with the `@tool` decorator so that the agent runner can discover the
JSON-serialisable signature and invoke it automatically.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_benefit_ids_for_year,
    fetch_benefit_amount,
    would_impact_effective_rate,
    get_audit_status,
    total_benefit_amount_for_year,
    total_impacting_amount_for_year,
)

###############################################################################
# Core tools – *actually required* for solving the task
###############################################################################


@_make_tool
def list_benefit_ids_for_year_tool(year: int) -> List[int]:  # noqa: D401
    """List all unrecognised-tax-benefit IDs for a fiscal year.

    Args:
        year: Fiscal year (e.g., 2010).
    Returns:
        A list of integer primary-key IDs representing benefit records for the
        specified year.
    """

    return list_benefit_ids_for_year(year)


@_make_tool
def fetch_benefit_amount_tool(benefit_id: int) -> float:  # noqa: D401
    """Fetch the dollar amount (in *millions*) of an unrecognised tax benefit.

    Args:
        benefit_id: Primary-key identifier of the benefit record.
    Returns:
        Dollar amount (millions) associated with the benefit.
    """

    return fetch_benefit_amount(benefit_id)


@_make_tool
def would_impact_effective_rate_tool(benefit_id: int) -> bool:  # noqa: D401
    """Determine whether a benefit would impact the effective tax rate.

    Args:
        benefit_id: Primary-key identifier of the benefit record.
    Returns:
        True if recognising the benefit would affect the effective tax rate;
        False otherwise.
    """

    return would_impact_effective_rate(benefit_id)


@_make_tool
def get_audit_status_tool(benefit_id: int) -> str:  # noqa: D401
    """Retrieve the current audit status for the given benefit ID.

    Args:
        benefit_id: Primary-key identifier of the benefit record.
    Returns:
        Audit status string (e.g., "open", "closed").  This is a *noise* tool
        that is not essential for computing the final answer but is provided
        for completeness.
    """

    return get_audit_status(benefit_id)


@_make_tool
def total_benefit_amount_for_year_tool(year: int) -> float:  # noqa: D401
    """Return the *total* amount of unrecognised tax benefits for a year.

    Args:
        year: Fiscal year (e.g., 2010).
    Returns:
        Aggregate amount (millions) of all benefits for the specified year.
    """

    return total_benefit_amount_for_year(year)


@_make_tool
def total_impacting_amount_for_year_tool(year: int) -> float:  # noqa: D401
    """Return the amount of benefits that would impact ETR for a year.

    Args:
        year: Fiscal year (e.g., 2010).
    Returns:
        Aggregate amount (millions) of those benefits that would impact the
        effective tax rate if recognised.
    """

    return total_impacting_amount_for_year(year)


# ----------------------------------------------------------------------------
# List of tool callables expected by *agent_runner.py*
# ----------------------------------------------------------------------------

TOOLS = [
    list_benefit_ids_for_year_tool,
    fetch_benefit_amount_tool,
    would_impact_effective_rate_tool,
    get_audit_status_tool,
    total_benefit_amount_for_year_tool,
    total_impacting_amount_for_year_tool,
]
