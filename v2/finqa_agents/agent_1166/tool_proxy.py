from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose *smolagents*-compatible tool wrappers so that `agent_runner.py` can
import the list `TOOLS` and run the LLM agent.  Each wrapper adds ONLY the
`@smolagents.tools.tool` decorator around an underlying helper function from
`tools_augmented.py`.  The wrapper docstrings follow the formatting rules that
*smolagents* uses to generate JSON schemas – every *parameter* and the
*return* value are explicitly described.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level helper functions (no DB/IO performed in this file directly)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_cash_flow_by_activity,
    compute_cash_flow_delta,
    list_working_capital_drivers,
    get_working_capital_driver_amount,
    sum_working_capital_contribution,
    get_financing_cash_flow_delta,
    get_acquisition_details,
    list_credit_facilities,
)

###############################################################################
# Primary tools – REQUIRED for the target question
###############################################################################

@_make_tool
def get_cash_flow_by_activity_tool(year: int, activity: str) -> float:  # noqa: D401
    """Return the cash-flow amount (in millions) for a given *activity*.

    Args:
        year: Fiscal year, e.g. ``2017``.
        activity: One of ``"operating"``, ``"investing"`` or ``"financing"``.

    Returns:
        Cash-flow amount expressed in millions of USD.
    """
    return get_cash_flow_by_activity(year, activity)


@_make_tool
def compute_cash_flow_delta_tool(year_start: int, year_end: int, activity: str = "operating") -> float:
    """Compute the change (Δ) in cash flow between two fiscal years.

    Args:
        year_start: Starting fiscal year (inclusive).
        year_end: Ending fiscal year (inclusive).
        activity: Cash-flow statement category – defaults to ``"operating"``.

    Returns:
        *amount_end − amount_start* (in millions of USD).
    """
    return compute_cash_flow_delta(year_start, year_end, activity=activity)


@_make_tool
def list_working_capital_drivers_tool(year: int) -> List[str]:
    """List the working-capital driver names recorded for *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        A list containing driver identifiers, e.g. ``["inventory", "receivables"]``.
    """
    return list_working_capital_drivers(year)


@_make_tool
def get_working_capital_driver_amount_tool(year: int, driver: str) -> float:
    """Return the cash-flow impact for a single working-capital *driver*.

    Args:
        year: Fiscal year (e.g. ``2017``).
        driver: Driver name (e.g. ``"inventory"``).

    Returns:
        Cash-flow impact in millions of USD (positive = source of cash).
    """
    return get_working_capital_driver_amount(year, driver)


@_make_tool
def sum_working_capital_contribution_tool(year: int) -> float:
    """Return the aggregate working-capital cash-flow contribution for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Sum of individual driver contributions (in millions of USD).
    """
    return sum_working_capital_contribution(year)

###############################################################################
# Supplementary / distraction tools – not needed to solve the task
###############################################################################

@_make_tool
def get_financing_cash_flow_delta_tool(year_start: int, year_end: int) -> float:
    """Compute the change in *financing* cash flow between two years.

    Args:
        year_start: Starting fiscal year (inclusive).
        year_end: Ending fiscal year (inclusive).

    Returns:
        Difference in financing cash flow, ``amount_end − amount_start`` (millions).
    """
    return get_financing_cash_flow_delta(year_start, year_end)


@_make_tool
def get_acquisition_details_tool(target_substring: str) -> List[Tuple[str, float]]:
    """Return acquisition details for targets containing *target_substring*.

    Args:
        target_substring: Case-insensitive substring to search for in the target name.

    Returns:
        A list of tuples ``(close_date, enterprise_value_in_millions)``.
    """
    return get_acquisition_details(target_substring)


@_make_tool
def list_credit_facilities_tool() -> List[Tuple[str, float, str]]:
    """List the company’s credit facilities.

    Args:
        None

    Returns:
        Tuples ``(facility_name, commitment_in_millions, maturity_date)``.
    """
    return list_credit_facilities()

###############################################################################
# Public export consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    get_cash_flow_by_activity_tool,
    compute_cash_flow_delta_tool,
    list_working_capital_drivers_tool,
    get_working_capital_driver_amount_tool,
    sum_working_capital_contribution_tool,
    get_financing_cash_flow_delta_tool,
    get_acquisition_details_tool,
    list_credit_facilities_tool,
]
