from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers found in ``tools_augmented.py`` as *smolagents* **Tools**
so that ``agent_runner.py`` can build a ``ToolCallingAgent`` around them.

A very thin wrapper layer is required because *smolagents* insists on a
Google-style docstring with an explicit description for **every** argument
and the return value – otherwise the library refuses to auto-generate the
JSON-schema that underpins tool calling.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_metrics,
    get_metric_id,
    get_year_id,
    get_metric_value,
    get_metric_value_by_name,
    get_segment_metric_value,
    compute_difference,
    format_as_percentage,
)

###############################################################################
# Wrapper functions turned into Tool objects via @_make_tool                  #
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return **all** metric names stored in the synthetic database.

    Args:
        None

    Returns:
        list[str]:
            Every entry contained in the ``metrics`` lookup table (e.g.,
            ``['gross_profit_margin', 'operating_profit_margin_adj', ...]``).
    """

    return list_available_metrics()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a human-readable *metric name* into its internal ``metric_id``.

    Args:
        metric_name (str):
            Exact text from ``metrics.name`` – for example
            ``'operating_profit_margin_adj'``.

    Returns:
        int: The surrogate key stored in ``metrics.metric_id``.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Convert a calendar year (e.g., ``2016``) to the corresponding ``year_id``.

    Args:
        year (int): The four-digit calendar year.

    Returns:
        int: The primary-key value from ``years.year_id``.
    """

    return get_year_id(year)


@_make_tool
def get_metric_value_tool(metric_id: int, year_id: int) -> float:
    """Fetch the numeric value for a given ``metric_id`` / ``year_id`` pair.

    Args:
        metric_id (int): Identifier obtained via :pyfunc:`get_metric_id_tool`.
        year_id (int): Identifier obtained via :pyfunc:`get_year_id_tool`.

    Returns:
        float: The raw number stored in ``metric_values.value`` (unit omitted).
    """

    return get_metric_value(metric_id, year_id)


@_make_tool
def get_metric_value_by_name_tool(metric_name: str, year: int) -> float:
    """Convenience wrapper that performs name → id look-ups internally.

    Args:
        metric_name (str): Human-readable metric identifier.
        year (int): Calendar year.

    Returns:
        float: The requested numeric value.
    """

    return get_metric_value_by_name(metric_name, year)


@_make_tool
def get_segment_metric_value_tool(segment_name: str, metric_name: str, year: int) -> float:
    """Return the value for *metric_name* within a given business *segment*.

    This tool is mostly a distractor – it is **not** required for the optimal
    reasoning path but is exposed to mimic a realistic, noisy environment.

    Args:
        segment_name (str): Name of the business segment (e.g., ``'North America'``).
        metric_name (str): Metric identifier (e.g., ``'revenue'``).
        year (int): Calendar year.

    Returns:
        float: Numeric value from ``segment_metric_values.value``.
    """

    return get_segment_metric_value(segment_name, metric_name, year)


@_make_tool
def compute_difference_tool(later_value: Union[int, float], earlier_value: Union[int, float]) -> float:
    """Compute *later_value − earlier_value* rounded to one decimal place.

    Args:
        later_value (float | int): Numeric value from the later period.
        earlier_value (float | int): Numeric value from the earlier period.

    Returns:
        float: The rounded difference.
    """

    return compute_difference(later_value, earlier_value)


@_make_tool
def format_as_percentage_tool(value: Union[int, float]) -> str:
    """Format *value* with one decimal place followed by a percent sign.

    Args:
        value (float | int): Numeric value to format – e.g., ``1.6``.

    Returns:
        str: Formatted percentage string – e.g., ``'1.6%'``.
    """

    return format_as_percentage(value)


###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_available_metrics_tool,
    get_metric_id_tool,
    get_year_id_tool,
    get_metric_value_tool,
    get_metric_value_by_name_tool,
    get_segment_metric_value_tool,
    compute_difference_tool,
    format_as_percentage_tool,
]
