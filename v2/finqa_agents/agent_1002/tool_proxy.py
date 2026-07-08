from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the tools that *smolagents* will make available to the LLM.

The functions below are *thin wrappers* around the core helper functions
implemented in ``tools_augmented.py``.  Each wrapper is decorated with
``@_make_tool`` so that *smolagents* can discover its signature and build a
JSON schema for the LLM to call.

Only the wrappers are exported through the ``TOOLS`` list, which is what
``agent_runner.py`` imports.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers that actually query the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisition_dates as _list_acquisition_dates,
    get_acquisition_id as _get_acquisition_id,
    list_financial_metrics as _list_financial_metrics,
    get_financial_metric as _get_financial_metric,
    list_segment_names as _list_segment_names,
    get_acquisition_ids_by_segment as _get_acquisition_ids_by_segment,
    get_distracting_metric as _get_distracting_metric,
)

###############################################################################
# 🎛️  Tool wrappers (exposed to the LLM)                                     #
###############################################################################

@_make_tool
def list_acquisition_dates() -> List[str]:
    """Return all acquisition dates present in the database.

    Returns:
        A list of ISO-8601 strings (YYYY-MM-DD) sorted in ascending order.
    """

    return _list_acquisition_dates()


@_make_tool
def get_acquisition_id(acquisition_date: str) -> Optional[int]:
    """Translate an acquisition date into its internal *acquisition_id*.

    Args:
        acquisition_date: The acquisition date in ISO-8601 format (YYYY-MM-DD).

    Returns:
        The integer *acquisition_id* if the date exists, otherwise ``None``.
    """

    return _get_acquisition_id(acquisition_date)


@_make_tool
def list_financial_metrics(acquisition_id: int) -> List[str]:
    """List all metric names recorded for a given acquisition.

    Args:
        acquisition_id: Internal identifier of the acquisition.

    Returns:
        A list of metric names, e.g. ``"purchase_price"`` or
        ``"net_tangible_assets"``.
    """

    return _list_financial_metrics(acquisition_id)


@_make_tool
def get_financial_metric(acquisition_id: int, metric: str) -> Optional[float]:
    """Fetch a numerical financial metric for an acquisition.

    Args:
        acquisition_id: Internal identifier of the acquisition.
        metric: Name of the metric to retrieve.

    Returns:
        The value expressed in *millions* of USD, or ``None`` if missing.
    """

    return _get_financial_metric(acquisition_id, metric)


# ---------------------------------------------------------------------------
# Supplementary / noise tools (not necessary for the optimal plan)           #
# ---------------------------------------------------------------------------

@_make_tool
def list_segment_names() -> List[str]:
    """Return all business-segment names contained in the database.

    Returns:
        A list of segment names such as ``"Commercial"`` or ``"Government"``.
    """

    return _list_segment_names()


@_make_tool
def get_acquisition_ids_by_segment(segment_name: str) -> List[int]:
    """Return acquisition IDs associated with a business segment.

    Args:
        segment_name: Segment name obtained from ``list_segment_names``.

    Returns:
        A list of *acquisition_id* values belonging to the segment (may be empty).
    """

    return _get_acquisition_ids_by_segment(segment_name)


@_make_tool
def get_distracting_metric(acquisition_id: int, metric: str) -> Optional[float]:
    """Return a non-essential (distracting) metric for an acquisition.

    Args:
        acquisition_id: Internal identifier of the acquisition.
        metric: Name of the distracting metric (e.g., ``"goodwill"``).

    Returns:
        The metric value, or ``None`` if that metric is absent.
    """

    return _get_distracting_metric(acquisition_id, metric)

###############################################################################
# 🔗  Aggregate all tool objects into a single list for *agent_runner.py*     #
###############################################################################

TOOLS = [
    list_acquisition_dates,
    get_acquisition_id,
    list_financial_metrics,
    get_financial_metric,
    list_segment_names,             # noise
    get_acquisition_ids_by_segment, # noise
    get_distracting_metric,         # noise
]
