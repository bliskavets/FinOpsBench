from __future__ import annotations

"""A thin wrapper that exposes the domain-specific functions in `tools_augmented.py`
through the @_make_tool decorator so that HuggingFace *smolagents* can discover
and invoke them.

Only the wrappers defined here (and collected in the `TOOLS` list) are imported
by `agent_runner.py`; the underlying business logic lives in `tools_augmented`.
"""

from typing import List, Dict, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *raw* business-logic functions (NOT decorated) from the tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_period_labels,
    list_metric_names_for_period,
    get_metric_value,
    calculate_percentage_change,
    list_share_repurchase_programs,
    get_authorized_amount_after,
)

###############################################################################
#                            Decorated tool wrappers                          #
###############################################################################


@_make_tool
def list_period_labels_tool() -> List[str]:
    """Return all period labels stored in the synthetic finance database."""

    return list_period_labels()


@_make_tool
def list_metric_names_for_period_tool(period_label: str) -> List[str]:
    """List every metric name recorded for *period_label*.

    Args:
        period_label: The exact textual period label (as returned by
            `list_period_labels_tool`).

    Returns:
        A list of metric names, e.g. ``["effective_price_per_share", ...]``.
    """

    return list_metric_names_for_period(period_label)


@_make_tool
def get_metric_value_tool(period_label: str, metric_name: str) -> Optional[float]:
    """Retrieve the numeric value of *metric_name* for *period_label*.

    Args:
        period_label: Period label
        metric_name:  Metric name to fetch

    Returns:
        The metric value as a float, or ``None`` if the pair is not present.
    """

    return get_metric_value(period_label, metric_name)  # type: ignore[return-value]


@_make_tool
def calculate_percentage_change_tool(old_price: float, new_price: float, decimal_places: int = 1) -> str:
    """Calculate the percentage change from *old_price* to *new_price*.

    Args:
        old_price:       Baseline value.
        new_price:       New value.
        decimal_places:  Number of decimal places to round the result to.

    Returns:
        A string such as ``"23.3%"``.
    """

    return calculate_percentage_change(old_price, new_price, decimal_places)


# ---------------------------------------------------------------------------
# The following two are *decoy* helpers – irrelevant to the target question
# but included so the agent sees the full environment.
# ---------------------------------------------------------------------------


@_make_tool
def list_share_repurchase_programs_tool() -> List[Dict[str, float]]:  # type: ignore[type-arg]
    """Return all share-repurchase program announcements. (Decoy)"""

    return list_share_repurchase_programs()


@_make_tool
def get_authorized_amount_after_tool(date_iso: str) -> List[Tuple[str, float]]:
    """Return repurchase programs announced *after* ``date_iso``. (Decoy)

    Args:
        date_iso: ISO-formatted date string (YYYY-MM-DD).

    Returns:
        A list of tuples ``(announced_on, authorized_amount)``.
    """

    return get_authorized_amount_after(date_iso)


###############################################################################
#                               Public export                                #
###############################################################################

TOOLS = [
    list_period_labels_tool,
    list_metric_names_for_period_tool,
    get_metric_value_tool,
    calculate_percentage_change_tool,
    list_share_repurchase_programs_tool,
    get_authorized_amount_after_tool,
]
