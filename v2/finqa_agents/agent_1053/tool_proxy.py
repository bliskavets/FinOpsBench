from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented-finance helper functions defined in *tools_augmented.py*
as callable `Tool` objects for a *smolagents* agent.  Each helper is wrapped
with `@_make_tool`; the resulting objects are collected in `TOOLS` which
`agent_runner.py` imports.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool  # decorator → Tool object

# ---------------------------------------------------------------------------
# Domain-specific primitive functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    quarterly_interest_component,
    distinct_components,
    yearly_interest_expense,
)

###############################################################################
# Wrapped versions – every argument must be documented for JSON schema creation
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the database, ordered newest → oldest.

    Args:
    Returns:
        A list of fiscal-year integers, e.g. ``[2016, 2015, 2014, ...]``.
    """

    return list_fiscal_years()


@_make_tool
def quarterly_interest_component_tool(year: int, component: str) -> List[Tuple[int, float]]:
    """Return the four quarterly amounts for a given *interest component*.

    Args:
        year: Fiscal year (e.g. ``2015``).
        component: Component name, such as ``"interest_incurred"`` or ``"capitalized_interest"``.
    Returns:
        A list of ``(quarter_number, amount)`` tuples ordered by quarter, e.g.
        ``[(1, 38.15), (2, 38.15), (3, 38.15), (4, 38.15)]``.
    """

    return quarterly_interest_component(year, component)


@_make_tool
def distinct_components_tool() -> List[str]:
    """List every distinct *component* name stored in the quarterly data.

    Args:
    Returns:
        A list of component names, e.g. ``["capitalized_interest", "interest_expense", ...]``.
    """

    return distinct_components()


@_make_tool
def yearly_interest_expense_tool(year: int) -> float:
    """Return the pre-aggregated yearly total for *interest expense* (distractor).

    Args:
        year: Fiscal year for which to retrieve the interest-expense total (e.g. ``2014``).
    Returns:
        Total *interest expense* for the specified year as a float.
    """

    return yearly_interest_expense(year)


# ---------------------------------------------------------------------------
# Aggregate all tool objects – order does not matter but keep it sensible
# ---------------------------------------------------------------------------
TOOLS = [
    list_fiscal_years_tool,
    quarterly_interest_component_tool,
    distinct_components_tool,
    yearly_interest_expense_tool,
]
