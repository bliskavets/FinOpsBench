from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions in ``tools_augmented.py`` as
*smolagents* tools.  Each wrapper is decorated with
``@smolagents.tools.tool`` and contains a Google-style docstring so that
*smolagents* can derive a JSON schema for structured calls.

`agent_runner.py` imports the variable ``TOOLS`` defined at the bottom of
this file.
"""

from typing import List, Dict

# ---------------------------------------------------------------------------
# Low-level domain logic implemented elsewhere
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    list_metric_names,
    get_segment_id,
    get_metric_id,
    get_financial_metric_value,
    compute_percentage,
    get_top_metrics_by_value,
)

# ---------------------------------------------------------------------------
# Decorator import – fall back to a no-op if *smolagents* is absent at
# import time (e.g. during static analysis).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – evaluator will provide smolagents

    def _make_tool(fn):  # noqa: D401
        """Fallback that simply returns *fn* unchanged when *smolagents* is
        unavailable at import time.
        """

        return fn


# ---------------------------------------------------------------------------
# Public wrappers
# ---------------------------------------------------------------------------

@_make_tool
def list_available_segments_tool() -> List[str]:
    """Return the names of all business segments stored in the database.

    Returns:
        A list such as `["Investing & Lending", "Investment Banking", ...]`.
    """

    return list_available_segments()


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return every metric name present in the database (may include noise).

    Returns:
        A list of metric names, for example `["equity securities", ...]`.
    """

    return list_metric_names()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:  # noqa: D401 – name fixed
    """Convert a segment *name* into its internal numeric identifier.

    Args:
        segment_name: Exact segment name as returned by
            `list_available_segments_tool()` (e.g. "Investing & Lending").

    Returns:
        Primary-key ID for the given segment.
    """

    return get_segment_id(segment_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Convert a metric *name* into its internal numeric identifier.

    Args:
        metric_name: Exact metric name as returned by
            `list_metric_names_tool()` (e.g. "equity securities").

    Returns:
        Primary-key ID for the given metric.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_financial_metric_value_tool(segment_id: int, metric_id: int, year: int) -> float:
    """Return the stored numeric value for a (segment, metric, year) tuple.

    Args:
        segment_id: Numeric ID obtained via `get_segment_id_tool()`.
        metric_id: Numeric ID obtained via `get_metric_id_tool()`.
        year: Four-digit fiscal year (e.g. 2014).

    Returns:
        The metric value (units: USD in millions).
    """

    return get_financial_metric_value(segment_id, metric_id, year)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, rounding: int = 0) -> str:
    """Compute *numerator / denominator* expressed as a percentage string.

    Args:
        numerator: Portion of interest.
        denominator: Total amount corresponding to 100 %.
        rounding: Number of decimal places to include (default `0` for a
            whole-number percentage).

    Returns:
        A string such as "67%" or "67.3%" depending on *rounding*.
    """

    return compute_percentage(numerator, denominator, rounding)


@_make_tool
def get_top_metrics_by_value_tool(segment_name: str, year: int, top_n: int = 3) -> Dict[str, float]:
    """Return the *top_n* metrics with the highest values for a segment/year.

    This is a *distractor* tool – it is **not** required to answer the target
    question but is provided to enlarge the agent's action space.

    Args:
        segment_name: Business-segment name (e.g. "Investing & Lending").
        year: Fiscal year of interest.
        top_n: Number of results to return (default `3`).

    Returns:
        A mapping from metric name to its numeric value, sorted in descending
        order by value.
    """

    return get_top_metrics_by_value(segment_name, year, top_n)


# ---------------------------------------------------------------------------
# Exported list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_segments_tool,
    list_metric_names_tool,
    get_segment_id_tool,
    get_metric_id_tool,
    get_financial_metric_value_tool,
    compute_percentage_tool,
    get_top_metrics_by_value_tool,  # distractor
]
