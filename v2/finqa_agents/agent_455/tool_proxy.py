from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin adapter layer that exposes the raw helper functions defined in
``tools_augmented.py`` as *smolagents*-compatible tools.  The
``agent_runner.py`` script imports the :pydata:`TOOLS` list from this file
and feeds it to a ``ToolCallingAgent``.

Each wrapper simply forwards the call to the underlying implementation while
adding a Google-style docstring so that *smolagents* can introspect the
parameter schema.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *raw* helper functions that actually hit the SQLite DB.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_executives_with_salary_for_year,
    get_base_salary_for_executive_and_year,
    get_top_n_salaries_for_year,
    get_highest_salary_for_year,
    get_second_highest_salary_for_year,
    list_all_executives,
    get_highest_salary_overall,
    get_average_salary_for_year,
)

###############################################################################
# Core tools – required for the optimal reasoning chain                      #
###############################################################################


@_make_tool
def list_executives_with_salary_for_year_tool(year: int) -> List[str]:
    """Return every executive that has a salary record for *year*.

    Args:
        year (int): Fiscal year (e.g. ``2017``).

    Returns:
        List[str]: Alphabetically-sorted executive names.
    """

    return list_executives_with_salary_for_year(year)


@_make_tool
def get_base_salary_for_executive_and_year_tool(name: str, year: int) -> int:
    """Return the exact base salary for an executive in a given year.

    Args:
        name (str): Full name of the executive as stored in the DB.
        year (int): Fiscal year (e.g. ``2017``).

    Returns:
        int: Base-salary amount in whole US dollars.
    """

    return get_base_salary_for_executive_and_year(name, year)


@_make_tool
def get_top_n_salaries_for_year_tool(year: int, n: int) -> List[int]:
    """Return the *n* largest salaries for the specified fiscal year.

    Args:
        year (int): Fiscal year of interest.
        n (int): How many top salaries to retrieve (must be positive).

    Returns:
        List[int]: Salaries in *descending* order.
    """

    return get_top_n_salaries_for_year(year, n)


@_make_tool
def get_highest_salary_for_year_tool(year: int) -> int:
    """Return the single highest salary recorded for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        int: Highest salary (USD).
    """

    return get_highest_salary_for_year(year)


@_make_tool
def get_second_highest_salary_for_year_tool(year: int) -> int:
    """Return the second-highest salary recorded for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        int: Second-highest salary (USD).
    """

    return get_second_highest_salary_for_year(year)

###############################################################################
# Supplementary / distractor tools – not needed by the best reasoning path   #
###############################################################################


@_make_tool
def list_all_executives_tool() -> List[str]:
    """Return *every* executive present in the database (all years).

    Returns:
        List[str]: Alphabetically-sorted list of names.
    """

    return list_all_executives()


@_make_tool
def get_highest_salary_overall_tool() -> int:
    """Return the absolute highest salary in the entire data set.

    Returns:
        int: Maximum salary found (USD).
    """

    return get_highest_salary_overall()


@_make_tool
def get_average_salary_for_year_tool(year: int) -> float:
    """Return the arithmetic mean salary for the given fiscal year.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Average salary (USD).
    """

    return get_average_salary_for_year(year)

# ---------------------------------------------------------------------------
# Public export consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    # Core tools
    list_executives_with_salary_for_year_tool,
    get_base_salary_for_executive_and_year_tool,
    get_top_n_salaries_for_year_tool,
    get_highest_salary_for_year_tool,
    get_second_highest_salary_for_year_tool,
    # Distraction tools
    list_all_executives_tool,
    get_highest_salary_overall_tool,
    get_average_salary_for_year_tool,
]