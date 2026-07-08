from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose a list called ``TOOLS`` that the *smolagents* runtime can consume.  Each
item in the list is a callable that has been decorated with
``@smolagents.tools.tool`` so that the library can automatically derive the
JSON schema for function-calling.

For the schema generation to succeed **every parameter and the return value**
MUST be documented in the docstring (``Args:`` / ``Returns:`` blocks).
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_years,
    get_segment_id,
    list_segment_aliases,
    get_metric_id,
    list_available_metrics,
    get_metric_value,
    collect_metric_over_years,
    compute_average,
    get_employee_count,  # deliberately included – not needed for the task
)

###############################################################################
# 1️⃣  Thin wrappers with fully-specified docstrings                          #
###############################################################################


@_make_tool
def list_years_tool(start_year: int, end_year: int) -> List[int]:
    """Return a list of consecutive calendar years (inclusive).

    Args:
        start_year: The first year in the desired range (e.g. ``2004``).
        end_year:   The last year in the desired range (e.g. ``2006``).

    Returns:
        A list containing every integer year from *start_year* to *end_year*,
        inclusive.  Example: ``[2004, 2005, 2006]``.
    """

    return list_years(start_year, end_year)


@_make_tool
def get_segment_id_tool(name_or_alias: str) -> int:
    """Translate a segment label into its internal identifier.

    Args:
        name_or_alias: The canonical segment name (e.g. ``"Space Systems"``)
            *or* one of its aliases (e.g. ``"Space"``).

    Returns:
        The integer ``id`` used internally by the SQLite database.
    """

    return get_segment_id(name_or_alias)


@_make_tool
def list_segment_aliases_tool(segment_name: str) -> List[str]:
    """List every alias that exists for the specified segment.

    Args:
        segment_name: The canonical name of the segment, **not** an alias
            (e.g. ``"Space Systems"``).

    Returns:
        A list containing zero or more aliases recorded for *segment_name*.
    """

    return list_segment_aliases(segment_name)


@_make_tool
def get_metric_id_tool(metric_code_or_name: str) -> int:
    """Return the internal id of a financial metric.

    Args:
        metric_code_or_name: Either the short metric *code* (e.g. ``"OP"``)
            or the full *name* (e.g. ``"operating_profit"``).

    Returns:
        The integer ``id`` associated with the metric inside the database.
    """

    return get_metric_id(metric_code_or_name)


@_make_tool
def list_available_metrics_tool() -> List[Dict[str, Any]]:
    """Return metadata for every metric present in the database.

    Args:
        None

    Returns:
        A list of dictionaries.  Each dict has the keys ``id``, ``code``,
        ``name`` and ``unit``.
    """

    return list_available_metrics()


@_make_tool
def get_metric_value_tool(segment_label: str, year: int, metric_code_or_name: str) -> float:
    """Fetch a single numeric metric value.

    Args:
        segment_label: Canonical segment name **or** alias (e.g. ``"Space"``).
        year:          Calendar year of interest (e.g. ``2005``).
        metric_code_or_name: Metric short code or full name.

    Returns:
        The numeric value of the requested metric (``float``).
    """

    return get_metric_value(segment_label, year, metric_code_or_name)


@_make_tool
def collect_metric_over_years_tool(
    segment_label: str,
    metric_code_or_name: str,
    years: List[int],
) -> List[float]:
    """Return metric values for multiple years in one call.

    Args:
        segment_label: Canonical segment name or alias.
        metric_code_or_name: Metric short code or full name.
        years: A list of calendar years for which the metric is requested.

    Returns:
        A list of numeric values corresponding **positionally** to ``years``.
        If data is missing for a given year, the entry will be ``None``.
    """

    return collect_metric_over_years(segment_label, metric_code_or_name, years)


@_make_tool
def compute_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of the supplied numbers.

    Args:
        numbers: List of numbers where ``None`` entries are ignored.

    Returns:
        The arithmetic mean (``float``) of all non-null entries in *numbers*.
    """

    return compute_average(numbers)


@_make_tool
def get_employee_count_tool(segment_label: str, year: int) -> int:
    """Return the employee head-count for a segment and year.

    (This is a *distraction* tool – it is not required for the canonical
    solution but is exposed to make the agent reason about relevance.)

    Args:
        segment_label: Canonical segment name or alias.
        year: Calendar year.

    Returns:
        The integer employee count.
    """

    return get_employee_count(segment_label, year)

###############################################################################
# 2️⃣  Public list consumed by *agent_runner.py*                             #
###############################################################################

TOOLS = [
    list_years_tool,
    get_segment_id_tool,
    list_segment_aliases_tool,
    get_metric_id_tool,
    list_available_metrics_tool,
    get_metric_value_tool,
    collect_metric_over_years_tool,
    compute_average_tool,
    get_employee_count_tool,
]
