from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the augmented–finance helper functions as *smolagents*-compatible tools
so that `agent_runner.py` can wire them into a ToolCallingAgent.

The wrappers do **not** add new logic; they simply forward to the underlying
implementations in `tools_augmented.py` while decorating each callable with
`smolagents.tools.tool` to auto-generate the JSON schemas required by the
smolagents runtime.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_metric_codes,
    search_metrics_by_keyword,
    get_metric_metadata,
    get_metric_value,
    compute_absolute_difference,
)

###############################################################################
# Thin wrappers around the domain helpers
###############################################################################


@_make_tool
def list_all_metric_codes_tool() -> List[str]:
    """Return every ``metric_code`` present in the metrics catalogue.

    Returns:
        List[str]: Alphabetically sorted list of ``metric_code`` strings.
    """

    return list_all_metric_codes()


@_make_tool
def search_metrics_by_keyword_tool(keyword: str) -> List[str]:
    """Case-insensitive search of metric *descriptions* for ``keyword``.

    Args:
        keyword: Sub-string to look for inside the description text.

    Returns:
        List[str]: Matching ``metric_code`` identifiers (may be empty).
    """

    return search_metrics_by_keyword(keyword)


@_make_tool
def get_metric_metadata_tool(metric_code: str) -> Tuple[str, str]:
    """Fetch the (description, unit) meta-data for *metric_code*.

    Args:
        metric_code: Internal identifier such as ``"REMARKETING_SUPPORT"``.

    Returns:
        Tuple[str, str]: ``(description, unit)`` for the requested metric.
    """

    return get_metric_metadata(metric_code)


@_make_tool
def get_metric_value_tool(metric_code: str, year: int) -> float:
    """Retrieve the numeric value recorded for *metric_code* in *year*.

    Args:
        metric_code: Internal identifier.
        year: Four-digit calendar year (e.g. 2013).

    Returns:
        float: Raw value stored in the database (interpret unit separately).
    """

    return get_metric_value(metric_code, year)


@_make_tool
def compute_absolute_difference_tool(a: float, b: float) -> float:
    """Return the absolute value of *a − b*.

    Args:
        a: First numeric operand.
        b: Second numeric operand.

    Returns:
        float: ``|a − b|``
    """

    return compute_absolute_difference(a, b)


###############################################################################
# Public registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_all_metric_codes_tool,
    search_metrics_by_keyword_tool,
    get_metric_metadata_tool,
    get_metric_value_tool,
    compute_absolute_difference_tool,
]