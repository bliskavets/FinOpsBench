from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the exact same set of *smolagents*-compatible tools that wrap the
functions in ``tools_augmented.py``.  The *agent_runner.py* script simply does
``from tool_proxy import TOOLS`` and passes this list to the LLM agent.

Every wrapper below is registered with the @_make_tool decorator so that
*smolagents* can build an OpenAI-function-calling schema automatically.  Make
sure that *each argument* mentioned in the function signature is **also**
described in the docstring – otherwise *smolagents* raises a
``DocstringParsingException``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_metric_names as _list_all_metric_names,
    list_aliases_for_metric as _list_aliases_for_metric,
    resolve_metric_alias as _resolve_metric_alias,
    list_available_years as _list_available_years,
    get_metric_value as _get_metric_value,
    calculate_percentage_change as _calculate_percentage_change,
    get_random_note as _get_random_note,
    sum_metric_over_year_range as _sum_metric_over_year_range,
)

###############################################################################
# Core tools – essential for the quantitative task                           #
###############################################################################


@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return every canonical metric name contained in the synthetic database.

    Args:
    Returns:
        A list of canonical metric names sorted alphabetically.
    """

    return _list_all_metric_names()


@_make_tool
def list_aliases_for_metric_tool(metric_name: str) -> List[str]:
    """Return all textual aliases for *metric_name*.

    Args:
        metric_name: The canonical metric name (e.g. ``"loans reported"``).
    Returns:
        A list of alias strings for the supplied metric.
    """

    return _list_aliases_for_metric(metric_name)


@_make_tool
def resolve_metric_alias_tool(alias: str) -> str:
    """Translate an alias found in narrative text to the canonical metric name.

    Args:
        alias: The alias string exactly as it appears in the text
                (e.g. ``"loans 2013 reported"``).
    Returns:
        The canonical metric name corresponding to *alias*.
    """

    return _resolve_metric_alias(alias)


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return a sorted list of calendar years present in the database.

    Args:
    Returns:
        A list of integers representing calendar years (e.g. ``[2010, …]``).
    """

    return _list_available_years()


@_make_tool
def get_metric_value_tool(metric_name: str, year: int) -> float:
    """Fetch the numeric value (in millions) for *metric_name* and *year*.

    Args:
        metric_name: Canonical metric name.
        year: Calendar year to query (e.g. ``2013``).
    Returns:
        The metric value expressed in millions of USD.
    """

    return _get_metric_value(metric_name, year)


@_make_tool
def calculate_percentage_change_tool(
    old_value: float,
    new_value: float,
    *,
    rounding: str = "nearest",
) -> str:
    """Compute percentage change between two values.

    Args:
        old_value: Baseline numeric value.
        new_value: Comparison numeric value.
        rounding: ``"nearest"`` (default) to return an integer percentage
                  or ``"exact"`` for a 4-dp float percentage.
    Returns:
        The percentage change formatted as a string with a trailing '%'.
    """

    return _calculate_percentage_change(old_value, new_value, rounding=rounding)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal solution     #
###############################################################################


@_make_tool
def get_random_note_tool(year: int) -> str:
    """Return an arbitrary narrative note for the specified *year*.

    This helper is purely a distractor; it is **not** required to obtain the
    quantitative answer but is exposed so that the agent has access to the
    full underlying toolkit.

    Args:
        year: The calendar year for which to retrieve a random note
              (e.g. ``2012``).
    Returns:
        A single note string associated with the given year.
    """

    return _get_random_note(year)


@_make_tool
def sum_metric_over_year_range_tool(metric_name: str, start_year: int, end_year: int) -> float:
    """Sum *metric_name* values across a closed year range inclusive.

    Args:
        metric_name: Canonical metric name to aggregate.
        start_year: First year in range (inclusive).
        end_year: Final year in range (inclusive).
    Returns:
        The cumulative value (in millions) for the metric across the range.
    """

    return _sum_metric_over_year_range(metric_name, start_year, end_year)

###############################################################################
# The list consumed by *agent_runner.py*                                      #
###############################################################################

TOOLS = [
    list_all_metric_names_tool,
    list_aliases_for_metric_tool,
    resolve_metric_alias_tool,
    list_available_years_tool,
    get_metric_value_tool,
    calculate_percentage_change_tool,
    get_random_note_tool,
    sum_metric_over_year_range_tool,
]
