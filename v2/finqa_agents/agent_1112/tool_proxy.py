from __future__ import annotations

"""Proxy module that exposes the *tools_augmented* helpers as
`smolagents` tools.  The `agent_runner.py` script imports the symbol
``TOOLS`` from this file and passes it to ``ToolCallingAgent``.

Each helper is wrapped with the ``@tool`` decorator supplied by
*smolagents*.  **Important**: for *smolagents* to build a JSON schema for
an individual tool, the docstring **must** include a description for
_every_ parameter under an ``Args:`` section (and likewise document the
return value).  The previous version omitted some argument descriptions,
causing ``DocstringParsingException``.  This revision fixes that.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # decorator expected by smolagents

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually do the work
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metric_groups,
    list_equity_submetric_names,
    list_years_for_segment_equity,
    get_earnings_for_segment_metric_year,
    sum_numbers,
    max_of_list,
    get_operating_expenses_for_segment_year,  # distraction / supplementary
)

# ---------------------------------------------------------------------------
# Wrap each helper with @_make_tool so the LLM can call it via smolagents
# ---------------------------------------------------------------------------


@_make_tool
def list_metric_groups_tool() -> List[str]:
    """Return **all** metric-group names available in the synthetic database.

    Args:
        None
    Returns:
        A list of metric-group names sorted alphabetically.
    """

    return list_metric_groups()


@_make_tool
def list_equity_submetric_names_tool() -> List[str]:
    """Return the metric names that belong to the *equity securities* group.

    Args:
        None
    Returns:
        A list of metric names (strings) sorted alphabetically.
    """

    return list_equity_submetric_names()


@_make_tool
def list_years_for_segment_equity_tool(segment_name: str) -> List[int]:
    """List calendar years for which *segment_name* reports equity-securities data.

    Args:
        segment_name: Exact business-segment name, for example
            ``"investing & lending"``.
    Returns:
        A list of integer years in ascending order.
    """

    return list_years_for_segment_equity(segment_name)


@_make_tool
def get_earnings_for_segment_metric_year_tool(
    segment_name: str,
    metric_name: str,
    year: int,
) -> int:
    """Return the earnings amount for a given *(segment, metric, year)* triple.

    Args:
        segment_name: Business-segment name, e.g. ``"investing & lending"``.
        metric_name:  Exact metric name such as
            ``"equity securities ᐟ corporate"``.
        year:         Calendar year expressed as an integer (e.g. ``2018``).
    Returns:
        The amount in *millions* of USD as an integer.
    """

    return get_earnings_for_segment_metric_year(segment_name, metric_name, year)


@_make_tool
def sum_numbers_tool(values: List[int]) -> int:
    """Return the arithmetic sum of *values*.

    Args:
        values: A list of integers to be summed.
    Returns:
        The sum of the integers contained in *values*.
    """

    return sum_numbers(values)


@_make_tool
def max_of_list_tool(values: List[int]) -> int:
    """Return the maximum integer contained in *values*.

    Args:
        values: A **non-empty** list of integers.
    Returns:
        The largest integer present in *values*.
    """

    return max_of_list(values)


# ---------------------------------------------------------------------------
# Distraction / supplementary tool (included to match full toolset)
# ---------------------------------------------------------------------------


@_make_tool
def get_operating_expenses_for_segment_year_tool(segment_name: str, year: int) -> int:
    """Return operating-expense amount for *segment_name* in *year*.

    Args:
        segment_name: Business-segment name whose operating expenses will be
            fetched.
        year: Calendar year expressed as an integer.
    Returns:
        Operating expenses in *millions* of USD for the given inputs.
    """

    return get_operating_expenses_for_segment_year(segment_name, year)


# ---------------------------------------------------------------------------
# Export the list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_metric_groups_tool,
    list_equity_submetric_names_tool,
    list_years_for_segment_equity_tool,
    get_earnings_for_segment_metric_year_tool,
    sum_numbers_tool,
    max_of_list_tool,
    get_operating_expenses_for_segment_year_tool,
]
