from __future__ import annotations

"""tool_proxy.py – bridges *tools_augmented.py* with HuggingFace **smolagents**.

The evaluation harness (``agent_runner.py``) expects a module that exposes a
variable called ``TOOLS`` – a list of *smolagents*-compatible tool objects.  We
therefore wrap every public helper from ``tools_augmented.py`` using the
``@tool`` decorator shipped with *smolagents* and collect the decorated
callables in that list.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_metrics_containing,
    get_metric_id,
    get_metric_name,
    get_metric_value,
    percentage_change,
    absolute_change,
    list_years_available,
    get_random_metric_value,
)

################################################################################
# One-to-one wrappers around the underlying domain helpers
################################################################################


@_make_tool
def list_metrics_containing_tool(keyword: str) -> List[str]:
    """Return metric names that contain a given substring (case-insensitive).

    Args:
        keyword: Substring to look for inside metric names (case-insensitive).

    Returns:
        A list of metric names that include *keyword*, sorted alphabetically.
    """
    return list_metrics_containing(keyword)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a *metric name* into its internal numeric identifier.

    Args:
        metric_name: The exact, human-readable metric name.

    Returns:
        The integer ``metric_id`` corresponding to *metric_name*.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_metric_name_tool(metric_id: int) -> str:
    """Translate a numeric ``metric_id`` back to its descriptive name.

    Args:
        metric_id: Numeric identifier of the metric.

    Returns:
        The human-readable metric name associated with *metric_id*.
    """
    return get_metric_name(metric_id)


@_make_tool
def get_metric_value_tool(year: int, metric_id: int) -> int:
    """Retrieve the amount (in millions USD) for a given (year, metric_id).

    Args:
        year: Fiscal year of interest (e.g., ``2009``).
        metric_id: Numeric identifier obtained via ``get_metric_id_tool``.

    Returns:
        The value of the metric expressed in millions of USD.
    """
    return get_metric_value(year, metric_id)


@_make_tool
def percentage_change_tool(old_value: float, new_value: float) -> str:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline figure.
        new_value: Comparison figure.

    Returns:
        Percent change, rounded to the nearest whole percent and suffixed with
        a percent sign – e.g., ``"84%"``.
    """
    return percentage_change(old_value, new_value)


@_make_tool
def absolute_change_tool(old_value: float, new_value: float) -> int:
    """Return the raw arithmetic difference ``new_value − old_value``.

    Args:
        old_value: Baseline figure.
        new_value: Comparison figure.

    Returns:
        The arithmetic difference between the two inputs (can be negative).
    """
    return absolute_change(old_value, new_value)


@_make_tool
def list_years_available_tool() -> List[int]:
    """List all fiscal years present in the synthetic finance database.

    Args:
        None

    Returns:
        A list of available years in ascending order.
    """
    return list_years_available()


@_make_tool
def get_random_metric_value_tool(year: int) -> Tuple[str, int]:
    """Return a random (metric name, value) pair for the specified year.

    Args:
        year: Fiscal year from which to sample a random metric.

    Returns:
        Tuple ``(metric_name, amount_millions)`` picked at random.  Primarily a
        distractor for exploration.
    """
    return get_random_metric_value(year)

################################################################################
# Public export consumed by ``agent_runner.py``
################################################################################

TOOLS = [
    list_metrics_containing_tool,
    get_metric_id_tool,
    get_metric_name_tool,
    get_metric_value_tool,
    percentage_change_tool,
    absolute_change_tool,
    list_years_available_tool,
    get_random_metric_value_tool,
]