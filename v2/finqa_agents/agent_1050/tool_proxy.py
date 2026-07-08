from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-helper functions implemented in ``tools_augmented.py`` as
smolagents-compatible tools.  Each adapter below is decorated with
``@_make_tool`` so that *smolagents* can automatically derive a JSON schema
from the function signature **and** the docstring.  Therefore every docstring
explicitly documents *all* parameters and the return type.

The list ``TOOLS`` – imported by ``agent_runner.py`` – contains every wrapped
function in the order we want them to be offered to the agent.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_segments,
    get_business_units_for_segment,
    get_unit_sales_for_year,
    compute_percentage,
    sum_numbers,
    get_random_wood_unit_sales,
)

###############################################################################
# Primary, task-relevant tools
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return the names of every reportable business segment.

    Args:
        None
    Returns:
        A list of segment names sorted alphabetically.
    """
    return list_segments()


@_make_tool
def get_business_units_for_segment_tool(segment_name: str) -> List[str]:
    """Return the business-unit names that belong to a given segment.

    Args:
        segment_name: Name of the segment whose constituent business units are
            requested.  The comparison is case-insensitive.
    Returns:
        A list of business-unit names (possibly empty if the segment is not
        present in the database).
    """
    return get_business_units_for_segment(segment_name)


@_make_tool
def get_unit_sales_for_year_tool(unit_name: str, year: int) -> Optional[int]:
    """Return sales (in millions USD) for *unit_name* in *year*.

    Args:
        unit_name: Business-unit name (case-insensitive).
        year: Fiscal year expressed as an integer (e.g., ``2005``).
    Returns:
        Sales in millions of USD for the specified unit and year, or ``None``
        if the combination does not exist in the database.
    """
    return get_unit_sales_for_year(unit_name, year)


@_make_tool
def compute_percentage_tool(part: int, whole: int) -> int:
    """Compute *part* expressed as a percentage of *whole*.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio (must be non-zero).
    Returns:
        The rounded whole-number percentage (e.g., ``76`` for 76 %).
    """
    return compute_percentage(part, whole)


@_make_tool
def sum_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of the supplied integers.

    Args:
        numbers: List of integers to add.
    Returns:
        The sum of all elements in *numbers*.
    """
    return sum_numbers(numbers)

###############################################################################
# Supplementary / distraction tool – not required for the optimal plan
###############################################################################


@_make_tool
def get_random_wood_unit_sales_tool(year: int) -> int:
    """Distractor: combined Lumber + Plywood sales for the specified year.

    Args:
        year: Fiscal year (e.g., ``2005``).
    Returns:
        Aggregate Lumber plus Plywood sales in millions USD.  This information
        is *irrelevant* for the target question but increases the search space
        for the agent.
    """
    return get_random_wood_unit_sales(year)

###############################################################################
# Public export expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_segments_tool,
    get_business_units_for_segment_tool,
    get_unit_sales_for_year_tool,
    compute_percentage_tool,
    sum_numbers_tool,
    get_random_wood_unit_sales_tool,
]
