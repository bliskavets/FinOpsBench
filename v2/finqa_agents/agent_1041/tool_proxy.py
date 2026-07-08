from __future__ import annotations

"""tool_proxy.py – exposes the augmented-finance helpers as *smolagents* tools
so that they can be imported by *agent_runner.py*.

The list in the public variable ``TOOLS`` mirrors the tool set hard-coded inside
agent.py.  Each wrapper fulfils the requirements of the ``@tool`` decorator from
*smolagents* (all parameters documented under an "Args:" section).
"""

from typing import List, Optional, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_segments,
    resolve_segment_name,
    get_segment_id,
    list_available_metrics,
    list_years_for_metric,
    get_financial_metric_value,
    get_currency_description,  # <- supplemental / distraction
)

###############################################################################
# Primary tools used in the correct reasoning chain                           #
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return all canonical business-segment names.

    Returns:
        A list of canonical segment names sorted alphabetically.
    """

    return list_segments()


@_make_tool
def resolve_segment_name_tool(name_or_alias: str) -> Optional[str]:
    """Resolve any segment reference (canonical name **or** alias) to the canonical name.

    Args:
        name_or_alias: Either the official segment name (e.g. "Home and Networks
            Mobility") or a known alias (e.g. "HN Mobility").

    Returns:
        The canonical segment name if resolution succeeds, otherwise ``None``.
    """

    return resolve_segment_name(name_or_alias)


@_make_tool
def get_segment_id_tool(canonical_name: str) -> Optional[int]:
    """Return the numeric identifier for a canonical segment.

    Args:
        canonical_name: The official segment name (case-insensitive).

    Returns:
        The integer primary-key (``segment_id``) for the segment or ``None`` if
        the segment cannot be found.
    """

    return get_segment_id(canonical_name)


@_make_tool
def list_available_metrics_tool(segment_id: int) -> List[str]:
    """List every metric recorded for the specified segment.

    Args:
        segment_id: The ``segment_id`` returned by :pyfunc:`get_segment_id_tool`.

    Returns:
        A list of metric identifiers such as ``["net_sales", "opex", ...]``.
    """

    return list_available_metrics(segment_id)


@_make_tool
def list_years_for_metric_tool(segment_id: int, metric: str) -> List[int]:
    """Return fiscal years that contain data for a given *(segment, metric)* pair.

    Args:
        segment_id: Numeric identifier of the business segment.
        metric:     Metric label to inspect (e.g. "net_sales").

    Returns:
        Sorted list of four-digit fiscal years (e.g. ``[2006, 2007, 2008]``).
    """

    return list_years_for_metric(segment_id, metric)


@_make_tool
def get_financial_metric_value_tool(segment_id: int, metric: str, year: int) -> Optional[Union[int, float]]:
    """Retrieve the numeric value for a metric of a segment in a specific year.

    Args:
        segment_id: Numeric identifier of the segment.
        metric:     Metric label to fetch (e.g. "net_sales").
        year:       Four-digit fiscal year.

    Returns:
        The metric value (``int``/``float``) in **millions** of U.S. dollars, or
        ``None`` if the value is not present in the database.
    """

    return get_financial_metric_value(segment_id, metric, year)


###############################################################################
# Supplemental / distraction tool                                             #
###############################################################################


@_make_tool
def get_currency_description_tool(code: str) -> Optional[str]:
    """Return the long English description of a currency code.

    Args:
        code: ISO currency code, e.g. "USD".

    Returns:
        Human-readable description of the currency (e.g. "United States Dollar")
        or ``None`` if the code is unknown.
    """

    return get_currency_description(code)


# ---------------------------------------------------------------------------
# Public tool registry – consumed by *agent_runner.py*                        
# ---------------------------------------------------------------------------

TOOLS = [
    list_segments_tool,
    resolve_segment_name_tool,
    get_segment_id_tool,
    list_available_metrics_tool,
    list_years_for_metric_tool,
    get_financial_metric_value_tool,
    get_currency_description_tool,  # <- decoy
]
