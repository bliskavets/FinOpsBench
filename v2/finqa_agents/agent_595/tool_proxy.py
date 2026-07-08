from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the finance-domain toolbox to *smolagents* via the `@tool` decorator so
that `agent_runner.py` can simply import `TOOLS` and pass them to the LLM
agent.  Each wrapper is a very thin layer around the real implementation found
in `tools_augmented.py`; it exists solely so that smolagents can introspect
signature / docstring metadata and execute the underlying function.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the **real** implementations that hit the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_commitment_types,
    get_total_commitment_amount,
    get_commitment_expiring_amount_for_year,
    get_years_with_nonzero_expiration,
    get_portfolio_total_expiring_amount_for_year,
)

###############################################################################
# Tool wrappers – exactly what the LLM will be allowed to call
###############################################################################


@_make_tool
def list_all_commitment_types_tool() -> List[str]:
    """Return every commitment category stored in the financial database."""

    return list_all_commitment_types()


@_make_tool
def get_total_commitment_amount_tool(commitment_type: str) -> float:
    """Return the aggregate (all-years) dollar amount for *commitment_type*.

    Args:
        commitment_type: Exact name of the commitment category (case-insensitive),
            e.g. "standby letters of credit".
    Returns:
        Total undiscounted amount (USD) associated with the commitment.
    """

    return get_total_commitment_amount(commitment_type)


@_make_tool
def get_commitment_expiring_amount_for_year_tool(commitment_type: str, year: int) -> float:
    """Return how much of *commitment_type* is scheduled to expire in *year*.

    Args:
        commitment_type: Commitment category (case-insensitive).
        year: Calendar year of interest (e.g. 2013).
    Returns:
        Dollar amount (USD) expiring in the specified year.
    """

    return get_commitment_expiring_amount_for_year(commitment_type, year)


@_make_tool
def get_years_with_nonzero_expiration_tool(commitment_type: str) -> List[int]:
    """List every year in which *commitment_type* has a non-zero scheduled expiry.

    Args:
        commitment_type: Commitment category.
    Returns:
        Sorted list of calendar years with non-zero expirations.
    """

    return get_years_with_nonzero_expiration(commitment_type)


@_make_tool
def get_portfolio_total_expiring_amount_for_year_tool(year: int) -> float:
    """Return the portfolio-wide dollar amount expiring in *year* across all commitments.

    Args:
        year: Calendar year (e.g. 2013).
    Returns:
        Aggregate dollar amount (USD) expiring in that year across the entire portfolio.
    """

    return get_portfolio_total_expiring_amount_for_year(year)


###############################################################################
# List exported to agent_runner.py
###############################################################################

TOOLS = [
    list_all_commitment_types_tool,
    get_total_commitment_amount_tool,
    get_commitment_expiring_amount_for_year_tool,
    get_years_with_nonzero_expiration_tool,
    get_portfolio_total_expiring_amount_for_year_tool,
]