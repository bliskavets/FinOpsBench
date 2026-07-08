from __future__ import annotations

"""
tool_proxy.py
-------------
Shim that makes the helper functions from ``tools_augmented.py`` available as
*smolagents* tools.  The public contract expected by ``agent_runner.py`` is a
single variable ``TOOLS`` – a list containing every decorated callable.

IMPORTANT:  The *smolagents* library parses a tool’s docstring to build the
JSON schema that is sent to the LLM.  Therefore every argument **must** be
listed under an ``Args:`` (or ``Parameters:``) section.  The previous version
missed some of those which caused ``DocstringParsingException``.  This release
adds complete per-argument descriptions so that schema generation succeeds.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import low-level helpers under private names so we can wrap them without
# overwriting.
# ---------------------------------------------------------------------------
from tools_augmented import (
    calculate_fraction as _calculate_fraction,
    get_acquisition_targets as _get_acquisition_targets,
    get_market_id as _get_market_id,
    get_market_share_percentage as _get_market_share_percentage,
    get_metric_id as _get_metric_id,
    get_segment_id as _get_segment_id,
    get_segment_sales as _get_segment_sales,
    list_all_segments as _list_all_segments,
    list_metrics_for_segment as _list_metrics_for_segment,
)

###############################################################################
# Primary tools – exactly those enumerated in *agent_system_prompt.txt*       #
###############################################################################


@_make_tool
def get_segment_id(segment_name: str) -> int:  # noqa: D401
    """Return the internal numeric ID of a business segment.

    Args:
        segment_name: Full segment name (case-insensitive) as stored in the
            database, e.g. ``"engineered products and solutions"``.

    Returns:
        The ``segment_id`` primary-key value.
    """

    return _get_segment_id(segment_name)


@_make_tool
def get_market_id(market_name: str) -> int:  # noqa: D401
    """Return the internal numeric ID of an end-market.

    Args:
        market_name: Name of the end-market (case-insensitive), e.g.
            ``"aerospace"`` or ``"automotive"``.

    Returns:
        The ``market_id`` primary-key value.
    """

    return _get_market_id(market_name)


@_make_tool
def get_metric_id(metric_name: str) -> int:  # noqa: D401
    """Return the internal numeric ID of a financial metric.

    Args:
        metric_name: Name of the metric (case-insensitive), e.g.
            ``"third_party_sales"`` or ``"EBITDA"``.

    Returns:
        The ``metric_id`` primary-key value corresponding to *metric_name*.
    """

    return _get_metric_id(metric_name)


@_make_tool
def get_segment_sales(
    segment_name: str,
    year: int,
    metric_name: str = "third_party_sales",
) -> float:
    """Retrieve the amount (USD millions) for *metric_name* of *segment_name*.

    Args:
        segment_name: Business-segment name.
        year: Fiscal year (e.g. ``2015``).
        metric_name: Financial metric to retrieve.  Defaults to
            ``"third_party_sales"``.

    Returns:
        Amount expressed in millions of U.S. dollars.
    """

    return _get_segment_sales(segment_name, year, metric_name)


@_make_tool
def get_market_share_percentage(segment_name: str, market_name: str, year: int) -> float:  # noqa: E501
    """Return the share (%) of *segment_name* sales attributable to *market_name*.

    Args:
        segment_name: Business-segment name.
        market_name: End-market name (e.g. ``"aerospace"``).
        year: Fiscal year.

    Returns:
        Share percentage, e.g. ``70.0`` for 70 %.
    """

    return _get_market_share_percentage(segment_name, market_name, year)


@_make_tool
def calculate_fraction(amount: float, percentage: float) -> float:  # noqa: D401
    """Return *percentage %* of *amount*.

    Args:
        amount: Base amount (must use the same units you expect in the result –
            in our dataset that is millions of U.S. dollars).
        percentage: Percentage to apply, e.g. ``70.0`` for 70 %.

    Returns:
        ``amount * percentage / 100`` with the same units as *amount*.
    """

    return _calculate_fraction(amount, percentage)


# ---------------------------------------------------------------------------
# Auxiliary / distraction tools (not required for the optimal reasoning path)
# ---------------------------------------------------------------------------


@_make_tool
def list_all_segments() -> List[str]:  # noqa: D401
    """List the names of all business segments available in the database.

    Args:
        None

    Returns:
        A list of segment names sorted alphabetically.
    """

    return _list_all_segments()


@_make_tool
def list_metrics_for_segment(segment_name: str) -> List[str]:  # noqa: D401
    """List every metric recorded for *segment_name*.

    Args:
        segment_name: Name of the segment whose metrics should be listed.

    Returns:
        A list of metric names.
    """

    return _list_metrics_for_segment(segment_name)


@_make_tool
def get_acquisition_targets(segment_name: str) -> List[str]:  # noqa: D401
    """Return companies acquired by *segment_name*.

    Args:
        segment_name: Name of the segment.

    Returns:
        A list of acquired-company names.  This information is decorative and
        not needed for the core calculation but is exposed for completeness.
    """

    return _get_acquisition_targets(segment_name)


###############################################################################
# Public export consumed by *agent_runner.py*                                 #
###############################################################################

TOOLS = [
    get_segment_id,
    get_market_id,
    get_metric_id,
    get_segment_sales,
    get_market_share_percentage,
    calculate_fraction,
    list_all_segments,
    list_metrics_for_segment,
    get_acquisition_targets,
]
