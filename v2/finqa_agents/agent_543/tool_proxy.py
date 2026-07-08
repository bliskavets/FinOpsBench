from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose every helper function defined in ``tools_augmented`` as a *smolagents*
compatible tool.  Each public function below is a **thin wrapper** around the
real implementation and is decorated with ``@_make_tool`` so that
*smolagents* can auto-generate a JSON schema for it.

Important:  *smolagents* parses Google-style docstrings to build that schema.
Therefore **every argument must be documented** in an ``Args:`` block – if a
parameter is missing the library raises a ``DocstringParsingException``.  The
previous version of this file forgot to do that for a couple of wrappers,
which broke the import in *agent_runner.py*.  This revision fixes the
problem.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_group_names,
    search_group_by_alias,
    list_metric_names_for_group_year,
    get_metric_value,
    convert_cumulative_index_to_total_return,
    pretty_format_number,
    # Decoy helpers – included for completeness
    get_dividend_yield,
    list_years_with_data_for_group,
)

###############################################################################
# Core tool wrappers                                                          #
###############################################################################


@_make_tool
def list_all_group_names_tool() -> List[str]:
    """Return the canonical names of every investment group stored in the DB.

    Returns:
        List[str]: Alphabetically sorted list of canonical group names.
    """

    return list_all_group_names()


@_make_tool
def search_group_by_alias_tool(alias: str) -> str:  # noqa: D401 – simple fwd
    """Resolve an *alias* to the canonical investment-group name.

    Args:
        alias: Any alternative spelling such as ``"s and p 500"``.

    Returns:
        str: Canonical investment-group name (e.g., ``"s&p 500"``).
    """

    return search_group_by_alias(alias)


@_make_tool
def list_metric_names_for_group_year_tool(group_name: str, year: int) -> List[str]:
    """List all metric identifiers stored for *group_name* in *year*.

    Args:
        group_name: Canonical investment-group name (e.g., ``"s&p 500"``).
        year: Calendar year of interest (e.g., ``2012``).

    Returns:
        List[str]: Sorted list of metric identifiers such as
            ``["cum_return_base100", "dividend_yield"]``.
    """

    return list_metric_names_for_group_year(group_name, year)


@_make_tool
def get_metric_value_tool(group_name: str, year: int, metric_name: str) -> float:
    """Fetch the numeric *value* of a specific metric.

    Args:
        group_name: Canonical investment-group name.
        year: Calendar year.
        metric_name: Metric identifier (e.g., ``"cum_return_base100"``).

    Returns:
        float: Metric value.
    """

    return get_metric_value(group_name, year, metric_name)


@_make_tool
def convert_cumulative_index_to_total_return_tool(cumulative_value: float) -> float:
    """Translate a *base-100* cumulative index into *percentage* total return.

    Args:
        cumulative_value: Cumulative index where 100 equals the 2011 base.

    Returns:
        float: Total return expressed in percentage points above the base.
    """

    return convert_cumulative_index_to_total_return(cumulative_value)


@_make_tool
def pretty_format_number_tool(value: float) -> str:
    """Format a float by stripping trailing zeros and any dangling decimal point.

    Args:
        value: Numeric value to format.

    Returns:
        str: Human-friendly string representation (e.g., ``"5.4"``).
    """

    return pretty_format_number(value)

###############################################################################
# Supplementary / distraction tools – *not* required for the optimal answer   #
###############################################################################


@_make_tool
def get_dividend_yield_tool(group_name: str, year: int) -> float:
    """Return the dividend yield for the specified group & year (noise tool).

    Args:
        group_name: Canonical investment-group name.
        year: Calendar year.

    Returns:
        float: Dividend yield (percent).
    """

    return get_dividend_yield(group_name, year)


@_make_tool
def list_years_with_data_for_group_tool(group_name: str) -> List[int]:
    """List every calendar year that has at least one metric for the group.

    Args:
        group_name: Canonical investment-group name.

    Returns:
        List[int]: Sorted list of calendar years.
    """

    return list_years_with_data_for_group(group_name)

###############################################################################
# Public export – the list that *agent_runner.py* expects                     #
###############################################################################

TOOLS = [
    list_all_group_names_tool,
    search_group_by_alias_tool,
    list_metric_names_for_group_year_tool,
    get_metric_value_tool,
    convert_cumulative_index_to_total_return_tool,
    pretty_format_number_tool,
    # Decoys
    get_dividend_yield_tool,
    list_years_with_data_for_group_tool,
]
