from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions defined in *tools_augmented.py* as
smolagents-compatible tools so that `agent_runner.py` can import and use them.

Every wrapper is decorated with `@_make_tool` from *smolagents.tools* and
contains a **Google-style docstring**.  The latter is important because
*smolagents* derives the JSON schema for the function arguments from the
free-form text; if an argument is undocumented the library raises an error.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_metric_names,
    list_regions,
    list_regions_by_metric,
    list_metric_years,
    get_metric_value,
    get_metric_unit,
)

###############################################################################
# Tool wrappers – each one simply forwards to the underlying helper
###############################################################################


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return every distinct metric name recorded in the finance database.

    Returns:
        A list containing the unique metric-name strings present in the
        `metrics` table, sorted alphabetically.
    """

    return list_metric_names()


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the canonical names of all regions / countries in the database.

    Returns:
        A list of region names (e.g. "u.k.", "u.s.", "france", …) sorted in
        ascending (alphabetical) order.
    """

    return list_regions()


@_make_tool
def list_regions_by_metric_tool(metric_name: str) -> List[str]:
    """Return the regions that report *metric_name* in **any** fiscal year.

    Args:
        metric_name: The *exact* metric name to search for – for example
            "combined experience loss".  The match is case sensitive because
            the underlying SQL query performs an exact string comparison.

    Returns:
        A list of region names that contain at least one row in the `metrics`
        table whose `metric_name` equals the supplied *metric_name*.
    """

    return list_regions_by_metric(metric_name)


@_make_tool
def list_metric_years_tool(region: str, metric_name: str) -> List[int]:
    """Enumerate fiscal years in which *region* reports *metric_name*.

    Args:
        region: Canonical region / country name, e.g. "u.k.".
        metric_name: Metric whose available fiscal years we wish to discover.

    Returns:
        A sorted list of integer fiscal years for which the specified metric is
        present in the chosen region.
    """

    return list_metric_years(region, metric_name)


@_make_tool
def get_metric_value_tool(region: str, metric_name: str, year: int) -> float:
    """Return the numeric value for the given *(region, metric, year)* triple.

    Args:
        region: Region / country name.
        metric_name: Name of the metric (e.g. "combined experience loss").
        year: Fiscal year (e.g. 2013).

    Returns:
        The metric's numeric value as a float.
    """

    return get_metric_value(region, metric_name, year)


@_make_tool
def get_metric_unit_tool(region: str, metric_name: str, year: int) -> str:
    """Return the unit of measure associated with a metric entry.

    Args:
        region: Region / country name.
        metric_name: Metric name.
        year: Fiscal year.

    Returns:
        The unit string (for example, "millions of USD").
    """

    return get_metric_unit(region, metric_name, year)


###############################################################################
# The list that *agent_runner.py* expects to import
###############################################################################

TOOLS = [
    list_metric_names_tool,
    list_regions_tool,
    list_regions_by_metric_tool,
    list_metric_years_tool,
    get_metric_value_tool,
    get_metric_unit_tool,
]
