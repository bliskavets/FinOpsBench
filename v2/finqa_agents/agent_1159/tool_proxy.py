from __future__ import annotations

"""tool_proxy.py
Expose the helper functions declared in *tools_augmented.py* as smolagents
compatible tools so that *agent_runner.py* can build a working
``ToolCallingAgent``.  Each helper is wrapped with the ``@_make_tool``
decorator which lets the LLM invoke it during reasoning.

The wrappers are deliberately thin – they simply forward all positional
arguments to the underlying implementation while providing rich doc-strings
for the language-model.
"""

from typing import Dict, List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    lookup_company_id,
    get_cumulative_return,
    get_baseline_investment,
    calc_percentage_change,
    list_all_sectors,
    get_company_special_events,
)

###############################################################################
# Core tools required to solve the cumulative-return question
###############################################################################


@_make_tool
def lookup_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal *id* of *company_name* from the ``companies`` table.

    Args:
        company_name: Human-readable company name (case-insensitive).

    Returns:
        The integer primary key for the company if found, otherwise ``None``.
    """

    return lookup_company_id(company_name)


@_make_tool
def get_cumulative_return_tool(company_id: int, year: int) -> Optional[float]:
    """Fetch the cumulative total return for *company_id* and *year*.

    Args:
        company_id: Numeric identifier obtained via :pyfunc:`lookup_company_id_tool`.
        year:       Fiscal year of interest (e.g. ``2013``).

    Returns:
        The cumulative total-return figure **assuming a $100 baseline
        investment**, or ``None`` if the record does not exist.
    """

    return get_cumulative_return(company_id, year)


@_make_tool
def get_baseline_investment_tool() -> float:
    """Retrieve the baseline dollar amount invested on 31-Dec-2008.

    This value serves as the starting point for every cumulative-return line
    in the performance graph.

    Returns:
        The baseline investment amount, normally ``100.0``.
    """

    return get_baseline_investment()


@_make_tool
def calc_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute the difference ``end_value – start_value``.

    When *start_value* equals 100 (as in this dataset) the delta directly
    represents the cumulative percentage gain or loss.

    Args:
        start_value: Starting numeric value.
        end_value:   Ending numeric value.

    Returns:
        The arithmetic difference between the two inputs.
    """

    return calc_percentage_change(start_value, end_value)


###############################################################################
# Additional / distraction tools – not required for the optimal chain of
# thought but exposed to the agent for completeness.
###############################################################################


@_make_tool
def list_all_sectors_tool() -> List[str]:
    """Return the distinct list of sectors present in the database.

    This helper is *not* needed for the main task; it simply increases the tool
    surface so the agent must choose wisely.
    """

    return list_all_sectors()


@_make_tool
def get_company_special_events_tool(company_name: str) -> List[Dict[str, str]]:  # type: ignore[override]
    """Retrieve any recorded special events for *company_name*.

    Args:
        company_name: Human-readable company name.

    Returns:
        A list of dictionaries, each containing ``date`` and ``description``
        keys that describe a special corporate event.
    """

    return get_company_special_events(company_name)


###############################################################################
# The list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    lookup_company_id_tool,
    get_cumulative_return_tool,
    get_baseline_investment_tool,
    calc_percentage_change_tool,
    list_all_sectors_tool,
    get_company_special_events_tool,
]
