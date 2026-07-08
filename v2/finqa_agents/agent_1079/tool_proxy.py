from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Proxy layer that exposes the domain-specific helpers implemented in
``tools_augmented.py`` as *smolagents* tools.  Each wrapper is decorated with
``@_make_tool`` so that the LLM can call the function via the JSON-Tool
interface.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_regions,
    get_average_advances,
    sum_numbers,
    percentage_change,
    get_average_advances_all_regions,
    get_long_term_debt,
)

###############################################################################
# Core tools that an agent needs to solve the task                            #
###############################################################################


@_make_tool
def list_regions_tool() -> List[str]:
    """Return every region name present in the database.

    Args:
        None

    Returns:
        A list of region identifiers (strings).
    """

    return list_regions()


@_make_tool
def get_average_advances_tool(region: str, year: int) -> float:
    """Return the average short-duration *advances* for a given region & year.

    Args:
        region: Region identifier, e.g. ``"us"`` or ``"non-us"`` (case-insensitive).
        year:   Calendar year (for example, ``2013``).

    Returns:
        Average advances expressed in **millions** of USD.
    """

    return get_average_advances(region, year)


@_make_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic **sum** of the supplied numeric values.

    Args:
        values: A list of numeric values to be added together.

    Returns:
        The numeric sum of *values* as a float.
    """

    return sum_numbers(values)


@_make_tool
def percentage_change_tool(new_value: float, old_value: float, decimals: int = 1) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The numerator / more-recent figure.
        old_value: The baseline figure used as the denominator.
        decimals:  Number of decimal places to include in the formatted
                   percentage string (default: ``1``).

    Returns:
        A string such as ``"3.1%"``.
    """

    return percentage_change(new_value, old_value, decimals)

###############################################################################
# Supplementary / distraction tools – not strictly required for the answer    #
###############################################################################


@_make_tool
def get_average_advances_all_regions_tool(year: int) -> float:
    """Return the *average across every region* for a given *year* (decoy).

    Args:
        year: Calendar year for which to fetch the statistic.

    Returns:
        The average (not total) advances across **all** regions, in millions
        of USD.
    """

    return get_average_advances_all_regions(year)


@_make_tool
def get_long_term_debt_tool(year: int) -> float:
    """Return the long-term-debt figure for the specified year (noise).

    Args:
        year: Calendar year.

    Returns:
        Long-term debt expressed in **billions** of USD.
    """

    return get_long_term_debt(year)

###############################################################################
# Public list imported by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_regions_tool,
    get_average_advances_tool,
    sum_numbers_tool,
    percentage_change_tool,
    get_average_advances_all_regions_tool,
    get_long_term_debt_tool,
]
