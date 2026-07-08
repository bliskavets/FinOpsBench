from __future__ import annotations

"""tool_proxy.py

Expose the helper functions in `tools_augmented.py` to *smolagents* by
wrapping every callable with the `@tool` decorator.  The `ToolCallingAgent`
constructed inside *agent_runner.py* imports the `TOOLS` list defined at the
bottom of this file – therefore every function placed in that list **must**
be decorated and have a doc-string that satisfies *smolagents*’ schema
extraction rules (i.e. every argument and the return value must be
explicitly documented).
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_metrics,
    get_metric_id,
    get_metric_category,
    get_metric_values,
    get_range_bounds,
    get_single_metric_value,
    compute_average,
    format_percentage,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the list of all metric names stored in the synthetic database.

    Args:
    Returns:
        A list with the *names* (strings) of every metric recorded in the
        SQLite database, ordered alphabetically.
    """

    return list_available_metrics()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Resolve a metric name to its internal numeric identifier.

    Args:
        metric_name: Human-readable name such as ``"risk_free_rate"``.

    Returns:
        The integer primary-key that uniquely identifies the metric inside the
        database.  A ``ValueError`` is raised if the metric is absent.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_metric_category_tool(metric_name: str) -> Optional[str]:
    """Return the (optional) category assigned to *metric_name*.

    Args:
        metric_name: Name whose category metadata should be fetched.

    Returns:
        The category string (e.g. ``"discount"``) or ``None`` when the metric
        has no category assigned.
    """

    return get_metric_category(metric_name)


@_make_tool
def get_metric_values_tool(metric_id: int, year: int) -> List[Tuple[str, float]]:
    """Retrieve all stored values for *metric_id* in *year*.

    Args:
        metric_id: Internal numeric id obtained via ``get_metric_id_tool``.
        year: Four-digit calendar year (e.g., ``2018``).

    Returns:
        A list of tuples ``[(bound, value), ...]`` where *bound* is one of
        ``"min"``, ``"max"`` or ``"single"`` and *value* is the numeric rate
        stored in the database.
    """

    return get_metric_values(metric_id, year)


@_make_tool
def get_range_bounds_tool(metric_id: int, year: int) -> Tuple[float, float]:
    """Return the minimum and maximum values recorded for a metric/year pair.

    Args:
        metric_id: Internal numeric id of the desired metric.
        year: Calendar year whose range values are requested.

    Returns:
        A 2-tuple ``(min_value, max_value)`` comprising the lower and upper
        endpoints of the stored range.  If either bound is missing a
        ``ValueError`` is raised.
    """

    return get_range_bounds(metric_id, year)


@_make_tool
def get_single_metric_value_tool(metric_id: int, year: int) -> float:
    """Return the single stored value for a non-range metric.

    Args:
        metric_id: Primary-key id of the metric.
        year: The calendar year whose value should be retrieved.

    Returns:
        The numeric value (as a ``float``) stored for the given
        ``metric_id``/``year`` combination.  A ``ValueError`` is raised when
        the metric is, in fact, stored as a range.
    """

    return get_single_metric_value(metric_id, year)


@_make_tool
def compute_average_tool(min_value: float, max_value: float) -> float:
    """Compute the arithmetic mean of two endpoints.

    Args:
        min_value: Lower-bound value.
        max_value: Upper-bound value.

    Returns:
        The arithmetic mean ``(min_value + max_value) / 2``.
    """

    return compute_average(min_value, max_value)


@_make_tool
def format_percentage_tool(value: float, digits: int = 3) -> str:
    """Convert a numeric rate into a clean percentage string.

    Args:
        value: The numeric rate to format (e.g., ``1.875`` for 1.875%).
        digits: Number of decimal places to keep *before* stripping trailing
            zeros.  Defaults to ``3`` which matches SEC filing precision.

    Returns:
        A human-readable percentage string with superfluous zeros removed, such
        as ``"1.875%"`` or ``"2%"``.
    """

    return format_percentage(value, digits)


###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_available_metrics_tool,
    get_metric_id_tool,
    get_metric_category_tool,
    get_metric_values_tool,
    get_range_bounds_tool,
    get_single_metric_value_tool,
    compute_average_tool,
    format_percentage_tool,
]
