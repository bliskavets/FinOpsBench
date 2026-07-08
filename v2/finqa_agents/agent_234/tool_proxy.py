from __future__ import annotations

"""tool_proxy.py
This module exposes the domain-specific functions contained in *tools_augmented.py*
through the `@_make_tool` decorator supplied by *smolagents*.  The decorated
wrappers are collected in the `TOOLS` list that `agent_runner.py` imports when
building a `ToolCallingAgent`.
"""

from typing import List, Optional, Tuple

from tools_augmented import (
    list_available_scenarios,
    get_scenario_name_by_year,
    list_assumptions_for_scenario,
    get_impact_on_pension_expense,
    list_all_pronouncements,
    get_employee_salary,
    get_market_close,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools (actually useful for solving the task)
###############################################################################


@_make_tool
def list_available_scenarios_tool() -> List[str]:
    """Return the names of every scenario stored in the SQLite database.

    Returns:
        List[str]: Scenario names (e.g., ["Baseline-2008", "Baseline-2009"].)
    """

    return list_available_scenarios()


@_make_tool
def get_scenario_name_by_year_tool(year: int) -> Optional[str]:
    """Given a calendar *year*, return the corresponding scenario name.

    Args:
        year (int): Calendar year (e.g., 2008).
    Returns:
        Optional[str]: Scenario name or ``None`` if the year is absent.
    """

    return get_scenario_name_by_year(year)


@_make_tool
def list_assumptions_for_scenario_tool(scenario_name: str) -> List[str]:
    """List the assumption-change descriptions evaluated for *scenario_name*.

    Args:
        scenario_name (str): Exact scenario identifier (e.g., "Baseline-2008").
    Returns:
        List[str]: Assumption descriptions stored in the DB.
    """

    return list_assumptions_for_scenario(scenario_name)


@_make_tool
def get_impact_on_pension_expense_tool(
    scenario_name: str,
    assumption_description: str,
) -> Optional[float]:
    """Return the estimated pension-expense impact for a specific assumption.

    Args:
        scenario_name (str): Scenario (e.g., "Baseline-2008").
        assumption_description (str): Exact assumption description.
    Returns:
        Optional[float]: Impact in *millions* of USD or ``None`` if missing.
    """

    return get_impact_on_pension_expense(scenario_name, assumption_description)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal plan
###############################################################################


@_make_tool
def list_all_pronouncements_tool() -> List[Tuple[str, str, int]]:
    """Return the accounting pronouncements table (decoy).

    Returns:
        List[Tuple[str, str, int]]: (code, description, issue_year).
    """

    return list_all_pronouncements()


@_make_tool
def get_employee_salary_tool(name: str) -> Optional[float]:
    """Fetch the salary of the employee called *name* (irrelevant helper).

    Args:
        name (str): Employee first name (case-sensitive).
    Returns:
        Optional[float]: Salary in USD or ``None`` if not found.
    """

    return get_employee_salary(name)


@_make_tool
def get_market_close_tool(index_name: str, date: str) -> Optional[float]:
    """Return market index close value on a given date (noise).

    Args:
        index_name (str): Market index (e.g., "S&P 500").
        date (str): ISO date string "YYYY-MM-DD".
    Returns:
        Optional[float]: Closing level or ``None`` if absent.
    """

    return get_market_close(index_name, date)

###############################################################################
# Public list imported by *agent_runner.py*
###############################################################################

TOOLS = [
    list_available_scenarios_tool,
    get_scenario_name_by_year_tool,
    list_assumptions_for_scenario_tool,
    get_impact_on_pension_expense_tool,
    # supplementary
    list_all_pronouncements_tool,
    get_employee_salary_tool,
    get_market_close_tool,
]
