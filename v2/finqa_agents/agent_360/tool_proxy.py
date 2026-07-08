from __future__ import annotations

"""tool_proxy.py – exposes the helper functions in tools_augmented.py as
*smolagents*-compatible tools.

The agent_runner.py script expects two things from this module:
  1. Each tool must be decorated with `smolagents.tools.tool` so that it
     becomes a *Tool* object that a ToolCallingAgent can invoke.
  2. A public list named ``TOOLS`` that contains **all** of those decorated
     Tool objects in whatever order we want the agent to see them.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the core domain helpers (do **not** expose raw SQL!)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_index_alias as _resolve_index_alias,
    get_yearly_values_for_index as _get_yearly_values_for_index,
    calculate_percentage_return as _calculate_percentage_return,
    list_all_index_names as _list_all_index_names,
    get_quarterly_values as _get_quarterly_values,
)

# ---------------------------------------------------------------------------
# Decorated wrapper functions – these are the actual *tools*
# ---------------------------------------------------------------------------


@_make_tool
def resolve_index_alias_tool(alias: str) -> int:
    """Return the internal numeric *id* that corresponds to a given market index.

    Args:
        alias: Any string that may refer to a known index – for example,
            "Dow Jones U.S. Technology Supersector Index", "DJUSTC", "Apple",
            etc.  The lookup is case-insensitive and checks both canonical
            names and recorded aliases.

    Returns:
        int: Primary-key value from the ``indices`` table identifying the index.
    """

    return _resolve_index_alias(alias)


@_make_tool
def get_yearly_values_for_index_tool(index_id: int, start_year: int, end_year: int) -> List[float]:
    """Fetch year-end values for ``index_id`` between two fiscal years.

    Args:
        index_id: Numeric id obtained from ``resolve_index_alias_tool``.
        start_year: First (earliest) fiscal year, inclusive.
        end_year: Last (latest) fiscal year, inclusive.

    Returns:
        List[float]: Chronologically ordered dollar values, one per year.
    """

    return _get_yearly_values_for_index(index_id, start_year, end_year)


@_make_tool
def calculate_percentage_return_tool(initial_value: float, final_value: float) -> float:
    """Compute the percentage change between two dollar amounts.

    Args:
        initial_value: The starting value – denominator in the return formula.
        final_value:   The ending value – numerator in the return formula.

    Returns:
        float: Percentage return calculated as ``(final_value - initial_value) / initial_value * 100``.
    """

    return _calculate_percentage_return(initial_value, final_value)


@_make_tool
def list_all_index_names_tool() -> List[str]:
    """Return the canonical names of all indices stored in the synthetic database.

    Args:
        None

    Returns:
        List[str]: Alphabetically sorted list of index names.  Mostly useful
        for exploration and therefore a potential distraction.
    """

    return _list_all_index_names()


@_make_tool
def get_quarterly_values_tool(index_id: int, year: int) -> List[Tuple[int, float]]:
    """Retrieve quarterly values for a specific index and fiscal year.

    Args:
        index_id: Numeric id of the index (see ``resolve_index_alias_tool``).
        year: Fiscal year for which quarterly information is requested.

    Returns:
        List[Tuple[int, float]]: A list of ``(quarter, value)`` pairs ordered
        from Q1 through Q4.  This tool is included mainly as noise – it is not
        needed for questions that involve *year-end* returns.
    """

    return _get_quarterly_values(index_id, year)


# ---------------------------------------------------------------------------
# The list that agent_runner.py will import
# ---------------------------------------------------------------------------
TOOLS = [
    resolve_index_alias_tool,
    get_yearly_values_for_index_tool,
    calculate_percentage_return_tool,
    list_all_index_names_tool,
    get_quarterly_values_tool,
]
