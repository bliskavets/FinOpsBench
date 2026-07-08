from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the helper functions in ``tools_augmented.py`` as *smolagents* tools so
that ``agent_runner.py`` can simply do ``from tool_proxy import TOOLS``.

Each wrapper is decorated with ``@_make_tool`` which turns the callable into a
``smolagents.tools.Tool`` object.  The only subtle requirement is that the
function *docstrings* must list **every** parameter in an ``Args:`` section
because *smolagents* derives the JSON schema for the tool from that text.  A
missing argument description will raise a ``DocstringParsingException`` – the
reason the previous version failed – so make sure every parameter is covered.
"""

from typing import List, Optional, Tuple

from tools_augmented import (
    list_available_segments,
    resolve_segment_alias,
    list_available_metrics,
    get_financial_metric,
    calculate_percentage_change,
    get_random_metric_value,
)

# ---------------------------------------------------------------------------
# smolagents decorator that converts functions into Tool objects
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Wrapper functions – *all* parameters documented for JSON-schema generation
# ---------------------------------------------------------------------------


@_make_tool
def list_available_segments_tool() -> List[str]:
    """Return the canonical list of business segment names present in the DB.

    Args:
        None
    Returns:
        A list of canonical segment names sorted alphabetically.
    """

    return list_available_segments()


@_make_tool
def resolve_segment_alias_tool(alias: str) -> Optional[str]:
    """Resolve an alias (e.g. "tps") into the canonical segment name.

    Args:
        alias: Human-readable alias or shorthand for a business segment.
    Returns:
        The canonical segment name if the alias exists, otherwise ``None``.
    """

    return resolve_segment_alias(alias)


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all metric names stored in the database.

    Args:
        None
    Returns:
        A list of metric names sorted alphabetically.
    """

    return list_available_metrics()


@_make_tool
def get_financial_metric_tool(segment: str, metric: str, year: int) -> Optional[float]:
    """Fetch a numeric metric for a specific segment and year.

    Args:
        segment: Canonical segment name (must exist in the ``segments`` table).
        metric: Metric name (must exist in the ``metrics`` table).
        year: Fiscal year for which the metric is requested (e.g. 2006).
    Returns:
        The numeric value if the (segment, metric, year) triplet exists; otherwise ``None``.
    """

    return get_financial_metric(segment, metric, year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float, digits: int = 0) -> str:
    """Compute and format the percentage change between two numbers.

    Args:
        new_value: The most recent / newer value.
        old_value: The baseline / older value.
        digits: Number of decimal places to include in the result (default: 0).
    Returns:
        A percentage string, e.g. ``"145%"`` or ``"12.34%"``.
    """

    return calculate_percentage_change(new_value, old_value, digits)


@_make_tool
def get_random_metric_value_tool(year: int) -> Tuple[str, str, float]:
    """Return a random ``(segment, metric, value)`` triple for the supplied year.

    Provided mainly as a *decoy* tool for exploration – it is **not** needed to
    solve the core task but increases the search space for the agent.

    Args:
        year: Fiscal year from which to sample a random record (e.g. 2004).
    Returns:
        A 3-tuple consisting of:
            1. ``segment`` – canonical segment name (str)
            2. ``metric`` – metric name (str)
            3. ``value``   – numeric value for the metric (float)
    """

    return get_random_metric_value(year)


# ---------------------------------------------------------------------------
# Public list that *agent_runner.py* expects
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_segments_tool,
    resolve_segment_alias_tool,
    list_available_metrics_tool,
    get_financial_metric_tool,
    calculate_percentage_change_tool,
    get_random_metric_value_tool,
]
