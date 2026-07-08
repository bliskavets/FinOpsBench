from __future__ import annotations

"""tool_proxy.py – Bridge layer exposing DB helper functions as *smolagents* tools.

This file wraps the pure-Python helpers defined in *tools_augmented.py* with the
`@tool` decorator from *smolagents*.  The wrapped callables are collected in the
`TOOLS` list that `agent_runner.py` imports.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level helper functions (no side-effects) pulled in from the toolbox.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_acquired_companies,
    list_reporting_units_for_company,
    get_goodwill_allocations_for_company,
    sum_amounts,
    calculate_absolute_difference,
    # Distractors – not required for the optimal reasoning path
    get_total_goodwill_for_segment,
    list_all_reporting_units,
)

###############################################################################
#                               TOOL WRAPPERS                                #
###############################################################################
# Each wrapper simply delegates to the underlying helper but provides a rich
# docstring so that *smolagents* can derive a JSON schema for argument/return
# types.
###############################################################################


@_make_tool
def list_all_acquired_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of every company present in the
    *acquisitions* table.

    Args:
        None
    Returns:
        List[str]: Company names sorted A→Z (case-insensitive).
    """

    return list_all_acquired_companies()


@_make_tool
def list_reporting_units_for_company_tool(company_name: str) -> List[str]:
    """List the reporting units that received goodwill from a given acquisition.

    Args:
        company_name (str): Exact (case-insensitive) acquisition name, e.g. "Firth Rixson".

    Returns:
        List[str]: Names of reporting units linked to *company_name*.
    """

    return list_reporting_units_for_company(company_name)


@_make_tool
def get_goodwill_allocations_for_company_tool(company_name: str) -> Dict[str, int]:
    """Retrieve the goodwill allocation breakdown for a specific acquisition.

    Args:
        company_name (str): Target company whose goodwill figures are needed.

    Returns:
        Dict[str, int]: Mapping ``{reporting_unit_name: amount_in_millions}``.
    """

    return get_goodwill_allocations_for_company(company_name)


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of a list of integers.

    Args:
        amounts (List[int]): Individual integer values to be added.

    Returns:
        int: Sum of *amounts* (0 if the list is empty).
    """

    return sum_amounts(amounts)


@_make_tool
def calculate_absolute_difference_tool(a: int, b: int) -> int:
    """Compute the absolute difference ``|a − b|`` between two integers.

    Args:
        a (int): First operand.
        b (int): Second operand.

    Returns:
        int: Non-negative difference between *a* and *b*.
    """

    return calculate_absolute_difference(a, b)

###############################################################################
#                    Supplementary / distraction wrappers                    #
###############################################################################


@_make_tool
def get_total_goodwill_for_segment_tool(segment_name: str) -> int:
    """Return the total goodwill allocated to a given reporting *segment*.

    Args:
        segment_name (str): Segment label, e.g. "Engineered Products and Solutions".

    Returns:
        int: Aggregate goodwill for *segment_name* (in millions of USD).
    """

    return get_total_goodwill_for_segment(segment_name)


@_make_tool
def list_all_reporting_units_tool() -> List[str]:
    """Return the names of every reporting unit present in the database.

    Args:
        None
    Returns:
        List[str]: Reporting-unit names sorted alphabetically.
    """

    return list_all_reporting_units()


# ---------------------------------------------------------------------------
# Public list imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_acquired_companies_tool,
    list_reporting_units_for_company_tool,
    get_goodwill_allocations_for_company_tool,
    sum_amounts_tool,
    calculate_absolute_difference_tool,
    # Distractors
    get_total_goodwill_for_segment_tool,
    list_all_reporting_units_tool,
]

__all__ = ["TOOLS"]