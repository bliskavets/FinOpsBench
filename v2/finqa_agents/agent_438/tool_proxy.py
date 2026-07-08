from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the database-access helpers defined in ``tools_augmented.py`` as
smolagents-compatible tools so that *agent_runner.py* can build a
ToolCallingAgent without depending on the hand-rolled ``agent.py`` that ships
with this repository.

Each public helper is wrapped with the ``@_make_tool`` decorator provided by
*smolagents*.  The wrappers keep the original function signatures and doc-
strings to give the LLM as much guidance as possible at prompt-construction
time.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying helper functions that interact with the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_debt_maturity_schedules,
    list_maturity_years,
    get_maturity_amount,
    list_bond_issues,          # distraction – not required for the task
    get_cash_flow_projection,  # distraction – not required for the task
)

###############################################################################
# Wrapper layer – every callable exposed to the LLM must be decorated
###############################################################################

@_make_tool
def list_debt_maturity_schedules_tool() -> List[Tuple[int, str]]:
    """Return *all* debt-maturity schedules contained in the database.

    Each element in the returned list is a tuple ``(schedule_id, description)``.
    """
    return list_debt_maturity_schedules()


@_make_tool
def list_maturity_years_tool(schedule_id: int) -> List[int]:
    """List every calendar year for which *schedule_id* records a maturity.

    Args:
        schedule_id: Numeric identifier of the maturity schedule.
    Returns:
        A list of years such as ``[2009, 2010, 2011]``.
    """
    return list_maturity_years(schedule_id)


@_make_tool
def get_maturity_amount_tool(schedule_id: int, year: int) -> int:
    """Return the amount (in thousands of USD) maturing in *year* for *schedule_id*.

    Args:
        schedule_id: Identifier of the maturity schedule.
        year: Calendar year of interest (e.g. ``2010``).
    Returns:
        Debt amount expressed in **thousands** of US dollars.
    """
    return get_maturity_amount(schedule_id, year)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – available but not required
# ---------------------------------------------------------------------------

@_make_tool
def list_bond_issues_tool():
    """Return a list of bond issues present in the database.

    Each element is a tuple ``(bond_name, issuer, face_value)``.
    """
    return list_bond_issues()


@_make_tool
def get_cash_flow_projection_tool(year: int, scenario: str = "base") -> float:
    """Return the projected cash-flow for *year* under the given *scenario*.

    Args:
        year: Fiscal year (e.g. ``2024``).
        scenario: Projection label (``"base"`` or ``"stress"``).
    Returns:
        Projected cash-flow in US dollars.
    """
    return get_cash_flow_projection(year, scenario)

###############################################################################
# Public export expected by agent_runner.py
###############################################################################

TOOLS = [
    list_debt_maturity_schedules_tool,
    list_maturity_years_tool,
    get_maturity_amount_tool,
    list_bond_issues_tool,
    get_cash_flow_projection_tool,
]
