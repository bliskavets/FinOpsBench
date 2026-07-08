from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes *smolagents*-compatible Tool objects that wrap the raw
helper functions implemented in ``tools_augmented.py``.  The list named
``TOOLS`` is imported by *agent_runner.py* and therefore must contain **all**
wrapped tool callables that an LLM agent is allowed to invoke.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_fiscal_year_id,
    get_balance_thousands,
    list_available_fiscal_years,
    get_movements_breakdown,
    get_first_open_tax_year,
    calculate_percentage_change,
)

###############################################################################
# Wrapper functions – each decorated with @_make_tool so that smolagents can
# translate between JSON function-calling and Python execution.
###############################################################################


@_make_tool
def get_fiscal_year_id_tool(fiscal_year: int) -> int:  # noqa: D401
    """Return the internal database identifier for the supplied fiscal year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g., 2011).

    Returns:
        The surrogate primary-key value used in the database for *fiscal_year*.
    """

    return get_fiscal_year_id(fiscal_year)


@_make_tool
def get_balance_thousands_tool(fiscal_year_id: int, balance_type: str) -> int:  # noqa: D401
    """Fetch the opening or closing balance (in thousands of USD).

    Args:
        fiscal_year_id: Internal identifier obtained via ``get_fiscal_year_id``.
        balance_type: Either "opening" or "closing" (case-insensitive).

    Returns:
        Amount expressed in *thousands* of U.S. dollars.
    """

    return get_balance_thousands(fiscal_year_id, balance_type)


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:  # noqa: D401
    """List every fiscal year present in the synthetic database.

    Returns:
        A sorted list of 4-digit fiscal years (e.g., [2009, 2010, 2011, …]).
    """

    return list_available_fiscal_years()


@_make_tool
def get_movements_breakdown_tool(fiscal_year_id: int) -> Dict[str, int]:  # noqa: D401
    """Return reconciliation line-items for the specified fiscal year.

    Args:
        fiscal_year_id: Surrogate key for the fiscal year of interest.

    Returns:
        Mapping from movement *category* to *amount_thousands*.
    """

    return get_movements_breakdown(fiscal_year_id)


@_make_tool
def get_first_open_tax_year_tool(jurisdiction: str) -> int:  # noqa: D401
    """Retrieve the earliest tax year still open for a jurisdiction (distractor).

    Args:
        jurisdiction: Jurisdiction name (case-insensitive, e.g., "Canada").

    Returns:
        The first open tax year for the jurisdiction.
    """

    return get_first_open_tax_year(jurisdiction)


@_make_tool
def calculate_percentage_change_tool(start_amount: float, end_amount: float) -> float:  # noqa: D401
    """Compute the percentage change from *start_amount* to *end_amount*.

    Args:
        start_amount: Starting value.
        end_amount: Ending value.

    Returns:
        Percentage change rounded to one decimal place (positive implies increase).
    """

    return calculate_percentage_change(start_amount, end_amount)

###############################################################################
# Public export – the list that *agent_runner.py* expects.
###############################################################################

TOOLS = [
    get_fiscal_year_id_tool,
    get_balance_thousands_tool,
    list_available_fiscal_years_tool,
    get_movements_breakdown_tool,
    get_first_open_tax_year_tool,
    calculate_percentage_change_tool,
]
