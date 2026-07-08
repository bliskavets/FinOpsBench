from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Wrappers that expose the public functions in *tools_augmented.py* to the
*smolagents* runtime.  Each wrapper has a **Google-style** docstring so that
`smolagents` can successfully derive a JSON schema for automatic tool
invocation.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool  # decorator used by smol-agents

# ---------------------------------------------------------------------------
# Import **actual** implementations under private aliases so we do not shadow
# the names we are about to export.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metric_names as _list_metric_names,
    get_metric_id as _get_metric_id,
    list_years_for_metric as _list_years_for_metric,
    get_yearly_metric_amount as _get_yearly_metric_amount,
    calculate_percentage_change as _calculate_percentage_change,
    get_quarterly_metric_amount as _get_quarterly_metric_amount,
    list_acquisitions as _list_acquisitions,
)

###############################################################################
#                                TOOL WRAPPERS                               #
###############################################################################


@_make_tool
def list_metric_names() -> List[str]:
    """Return every metric name present in the database.

    Returns:
        A sorted list of metric names.
    """
    return _list_metric_names()


@_make_tool
def get_metric_id(metric_name: str) -> int:
    """Resolve *metric_name* to its surrogate key.

    Args:
        metric_name: Human-readable metric identifier (e.g., ``"balance_end"``).

    Returns:
        Integer primary-key that represents the supplied metric.
    """
    return _get_metric_id(metric_name)


@_make_tool
def list_years_for_metric(metric_name: str, unit: Optional[str] = None) -> List[int]:
    """List fiscal years that contain data for *metric_name*.

    Args:
        metric_name: Metric for which years should be listed.
        unit: Optional unit filter (e.g., ``"million"``).  If ``None``, all
            units are considered.

    Returns:
        Sorted list of fiscal years that have data for the metric.
    """
    return _list_years_for_metric(metric_name, unit)


@_make_tool
def get_yearly_metric_amount(year: int, metric_name: str, unit: str = "million") -> float:
    """Fetch the value for (*year*, *metric_name*).

    Args:
        year: Fiscal year (e.g., ``2018``).
        metric_name: Metric name (e.g., ``"balance_end"``).
        unit: Unit of measure to filter by.  Defaults to ``"million"``.

    Returns:
        Numeric amount associated with the specified key.
    """
    return _get_yearly_metric_amount(year, metric_name, unit)


@_make_tool
def calculate_percentage_change(initial_value: float, final_value: float, decimals: int = 2) -> float:
    """Compute the percentage change between two values.

    Args:
        initial_value: Starting value.
        final_value: Ending value.
        decimals: Number of decimal places to round the result to. Defaults to
            ``2``.

    Returns:
        Percentage change, rounded to *decimals* decimal places.
    """
    return _calculate_percentage_change(initial_value, final_value, decimals)


# ----------------------------- Distractor tools ----------------------------


@_make_tool
def get_quarterly_metric_amount(year: int, quarter: int, metric_name: str, unit: str = "million") -> float:
    """Return quarterly data for a given metric.  (Mostly a distraction.)

    Args:
        year: Fiscal year.
        quarter: Quarter number (1-4).
        metric_name: Name of the metric.
        unit: Unit of measure to filter by. Defaults to ``"million"``.

    Returns:
        The quarterly amount that matches the supplied keys.
    """
    return _get_quarterly_metric_amount(year, quarter, metric_name, unit)


@_make_tool
def list_acquisitions() -> List[Tuple[str, str, float]]:
    """List every acquisition transaction stored in the database.

    Returns:
        A list of tuples ``(target_name, closing_date, purchase_price)``.
    """
    return _list_acquisitions()


###############################################################################
#                               TOOLS EXPORT                                 #
###############################################################################

TOOLS = [
    list_metric_names,
    get_metric_id,
    list_years_for_metric,
    get_yearly_metric_amount,
    calculate_percentage_change,
    # distractors
    get_quarterly_metric_amount,
    list_acquisitions,
]
