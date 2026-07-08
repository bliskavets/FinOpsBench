from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the public helper functions defined in *tools_augmented.py* through
HuggingFace *smolagents* `@tool` decorator so that a `ToolCallingAgent` can
invoke them.  The decorated callables are gathered in the `TOOLS` list, which
is what `agent_runner.py` imports.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_metric_names,
    get_metric_id,
    list_years_for_metric,
    get_metric_value,
    compute_difference,
    compare_metric_between_years,
    get_required_collateral,  # distraction / noise
    get_database_path,        # informational only
)

###############################################################################
# Core analytical tools                                                      #
###############################################################################


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return every metric name stored in the synthetic finance database."""

    return list_metric_names()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Map a *metric name* to its numeric identifier.

    Args:
        metric_name: Exact metric name.
    Returns:
        Integer `metric_id` corresponding to *metric_name*.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """List fiscal years that have a stored value for the given metric.

    Args:
        metric_id: Identifier obtained from `get_metric_id_tool`.
    Returns:
        Sorted list of years as integers.
    """

    return list_years_for_metric(metric_id)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> int:
    """Fetch the stored value (USD millions) for *metric_id* in *year*.

    Args:
        metric_id: Numeric identifier of the metric.
        year: Fiscal year (e.g., 2014).
    Returns:
        Stored value in USD millions.
    """

    return get_metric_value(metric_id, year)


@_make_tool
def compute_difference_tool(later_value: int, earlier_value: int) -> int:
    """Compute ``later_value − earlier_value``.

    Args:
        later_value: Value for the more recent year.
        earlier_value: Value for the earlier year.
    Returns:
        Arithmetic difference (can be negative).
    """

    return compute_difference(later_value, earlier_value)


@_make_tool
def compare_metric_between_years_tool(metric_name: str, year_new: int, year_old: int) -> int:
    """Return the change for `metric_name` between two fiscal years.

    Internally chains other primitive tools.

    Args:
        metric_name: Exact metric name.
        year_new: Later fiscal year.
        year_old: Earlier fiscal year.
    Returns:
        Difference in stored units (year_new − year_old).
    """

    return compare_metric_between_years(metric_name, year_new, year_old)

###############################################################################
# Supplementary / distraction tools                                          #
###############################################################################


@_make_tool
def get_required_collateral_tool(year: int, downgrade_level: str) -> int:
    """Return hypothetical collateral required for the specified downgrade.

    Args:
        year: Fiscal year (e.g., 2014).
        downgrade_level: Either "1-notch" or "2-notch".
    Returns:
        Collateral amount in USD millions.
    """

    return get_required_collateral(year, downgrade_level)


@_make_tool
def get_database_path_tool() -> str:
    """Return the filesystem path of the underlying SQLite database."""

    return get_database_path()

###############################################################################
# Registry consumed by agent_runner.py                                       #
###############################################################################

TOOLS = [
    list_metric_names_tool,
    get_metric_id_tool,
    list_years_for_metric_tool,
    get_metric_value_tool,
    compute_difference_tool,
    compare_metric_between_years_tool,
    get_required_collateral_tool,
    get_database_path_tool,
]
