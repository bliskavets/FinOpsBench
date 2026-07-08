from __future__ import annotations

"""tool_proxy.py
Expose every helper from *tools_augmented.py* as a *smolagents* tool that the
LLM can call.  Each wrapper has a fully-specified Google-style docstring so that
*smolagents* can auto-generate a JSON schema for the function signature.

The public symbol `TOOLS` (a list of decorated callables) is what
`agent_runner.py` imports and feeds to the `ToolCallingAgent`.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_region_names,
    list_aliases_for_region,
    get_region_canonical_name,
    get_latest_metric_value,
    get_metric_history,
    compute_percentage,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def list_all_region_names_tool() -> List[str]:
    """Return every canonical geographic region name stored in the database.

    Args:
        None

    Returns:
        A list of canonical region names (strings).
    """

    return list_all_region_names()


@_make_tool
def list_aliases_for_region_tool(region_name: str) -> List[str]:
    """Return all aliases that refer to *region_name*.

    Args:
        region_name: The **canonical** region name whose aliases should be
            returned (e.g. "United States and Canada").

    Returns:
        A list of alias strings for the supplied region.
    """

    return list_aliases_for_region(region_name)


@_make_tool
def get_region_canonical_name_tool(possible_name: str) -> str:
    """Resolve *possible_name* (canonical name **or** alias) to its canonical
    region name.

    Args:
        possible_name: Either a canonical region name (e.g. "Europe") **or** an
            alias (e.g. "US & Canada").

    Returns:
        The canonical region name that *possible_name* maps to.
    """

    return get_region_canonical_name(possible_name)


@_make_tool
def get_latest_metric_value_tool(region_name: str, metric_name: str) -> float:
    """Return the most recent value of *metric_name* for *region_name*.

    Args:
        region_name: Canonical region name (e.g. "Asia").
        metric_name: Name of the metric, such as "door_count".

    Returns:
        The latest numeric metric value recorded for the given region and
        metric.
    """

    return get_latest_metric_value(region_name, metric_name)


@_make_tool
def get_metric_history_tool(region_name: str, metric_name: str) -> List[Tuple[str, float]]:
    """Return the full dated history of *metric_name* for *region_name*.

    Args:
        region_name: Canonical region name.
        metric_name: Metric to query (e.g. "door_count").

    Returns:
        A list of tuples ``(as_of_date, metric_value)``, ordered newest-first.
    """

    return get_metric_history(region_name, metric_name)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 0) -> str:
    """Compute *part* / *whole* as a percentage string.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        decimals: Number of decimal places to include (default **0** for a
            whole-number percentage).

    Returns:
        Percentage formatted as a string that ends with "%" (e.g. "55%").
    """

    return compute_percentage(part, whole, decimals)


###############################################################################
# Public export – the list that agent_runner.py expects                       #
###############################################################################

TOOLS = [
    list_all_region_names_tool,
    list_aliases_for_region_tool,
    get_region_canonical_name_tool,
    get_latest_metric_value_tool,
    get_metric_history_tool,
    compute_percentage_tool,
]
