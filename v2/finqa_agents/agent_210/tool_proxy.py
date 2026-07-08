from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose exactly the same callable surface that exists in *tools_augmented.py*,
but each function is wrapped with the `@tool` decorator provided by the
*smolagents* package so that they can be consumed by a `ToolCallingAgent`.

The *smolagents* library is quite strict about docstrings: every parameter in
 the function signature **must** be documented under an ``Args:`` section (in
Google-style format).  Failure to do so raises a
``DocstringParsingException`` when the decorator attempts to auto-generate the
JSON schema that LLMs rely on for tool calling.  The previous version of this
file omitted those argument descriptions and therefore crashed at import
 time.

This revision adds fully-specified docstrings for each wrapper function so that
schema generation succeeds.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool  # decorator used by smolagents

# ---------------------------------------------------------------------------
# Import the underlying business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_period_id,
    get_valuation_movement,
    get_valuation_balance,
    list_movements_for_year,
    get_pension_plan_funding,
    get_average_funding,
)

# ---------------------------------------------------------------------------
# Core tools – required to solve the target question
# ---------------------------------------------------------------------------

@_make_tool
def get_period_id_tool(year: int) -> int:  # noqa: D401
    """Return the accounting *period_id* that corresponds to a calendar year.

    Args:
        year: Calendar year, for example **2014**.

    Returns:
        Integer *period_id* used internally by the database.
    """

    return get_period_id(year)


@_make_tool
def get_valuation_movement_tool(period_id: int, movement_type: str) -> int:  # noqa: D401
    """Fetch a valuation-allowance movement amount.

    Args:
        period_id: Internal identifier obtained via ``get_period_id``.
        movement_type: Either ``"increase"`` or ``"decrease"``.

    Returns:
        Signed integer amount for the requested movement.
    """

    return get_valuation_movement(period_id, movement_type)


@_make_tool
def get_valuation_balance_tool(period_id: int, balance_type: str) -> int:  # noqa: D401
    """Retrieve a balance amount for the supplied period.

    Args:
        period_id: Internal identifier for the fiscal period.
        balance_type: ``"start_balance"`` or ``"end_balance"``.

    Returns:
        Integer balance amount corresponding to ``balance_type``.
    """

    return get_valuation_balance(period_id, balance_type)


@_make_tool
def list_movements_for_year_tool(year: int) -> Dict[str, int]:  # noqa: D401
    """Return *all* valuation-allowance movements for a given year.

    Args:
        year: Calendar year (e.g. **2014**).

    Returns:
        Mapping of movement types to their signed amounts, e.g.
        ``{"increase": 2014, "decrease": -3176}``.
    """

    return list_movements_for_year(year)

# ---------------------------------------------------------------------------
# Distractor / auxiliary tools – not required for the optimal solution
# ---------------------------------------------------------------------------

@_make_tool
def get_pension_plan_funding_tool(year: int) -> float:  # noqa: D401
    """Fetch the company's pension-plan funding figure (noise tool).

    Args:
        year: Calendar year of interest.

    Returns:
        Floating-point funding amount (USD millions).
    """

    return get_pension_plan_funding(year)


@_make_tool
def get_average_funding_tool(start_year: int, end_year: int) -> float:  # noqa: D401
    """Calculate average pension funding across a range of years (noise).

    Args:
        start_year: First year in the interval (inclusive).
        end_year: Last year in the interval (inclusive).

    Returns:
        The average funding level across the specified years.
    """

    return get_average_funding(start_year, end_year)

# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS: List = [
    get_period_id_tool,
    get_valuation_movement_tool,
    get_valuation_balance_tool,
    list_movements_for_year_tool,
    get_pension_plan_funding_tool,
    get_average_funding_tool,
]

__all__ = ["TOOLS"]