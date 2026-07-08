from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions contained in *tools_augmented.py*
 as *smolagents*-compatible tools.  The agent_runner.py script simply imports
 the symbol ``TOOLS`` from this file and passes it to the *smolagents*
 ``ToolCallingAgent`` constructor.

For every public helper in *tools_augmented.py* we create a thin wrapper that
adds a descriptive docstring so that *smolagents* can auto-generate the JSON
schema expected by the OpenAI Tool Calling interface.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying helper functions (operate directly on the SQLite dataset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metrics_by_category,
    fetch_metric_id,
    fetch_value_by_id,
    compute_percentage,
    get_metric_description,
    list_all_categories,
    get_peak_exposure,
)

###############################################################################
# Primary tools – required to solve the task
###############################################################################


@_make_tool
def list_metrics_by_category_tool(category_name: str) -> List[str]:
    """Return *all* metric names that belong to the specified risk category.

    Args:
        category_name: The category whose metrics should be listed
                        (e.g. ``"credit-risk"``).

    Returns:
        A list of metric names that reside in the requested category.
    """

    return list_metrics_by_category(category_name)


@_make_tool
def fetch_metric_id_tool(metric_name: str) -> int:
    """Translate a metric's *canonical name* into its numeric identifier.

    Args:
        metric_name: Name of the metric as stored in the DB.

    Returns:
        Integer primary-key ID for the metric.
    """

    return fetch_metric_id(metric_name)


@_make_tool
def fetch_value_by_id_tool(metric_id: int, year: int) -> float:
    """Fetch the recorded amount (in billions) for a metric in the given year.

    Args:
        metric_id: Numeric ID returned by ``fetch_metric_id_tool``.
        year: Calendar year of interest (e.g. 2017).

    Returns:
        Amount in *billions of USD*.
    """

    return fetch_value_by_id(metric_id, year)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float) -> str:
    """Compute *numerator as a percent of denominator* and format as ``"NN%"``.

    Args:
        numerator: The part.
        denominator: The whole.

    Returns:
        Percentage rounded to the nearest whole number with a trailing % sign.
    """

    return compute_percentage(numerator, denominator)

###############################################################################
# Supplementary / distraction tools – not essential for the optimal plan
###############################################################################


@_make_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Return the human-readable description for a metric (context only).

    Args:
        metric_name: Metric whose description is desired.

    Returns:
        A free-text description string.
    """

    return get_metric_description(metric_name)


@_make_tool
def list_all_categories_tool() -> List[str]:
    """List *all* risk categories present in the dataset.

    Returns:
        A list of category names (strings).
    """

    return list_all_categories()


@_make_tool
def get_peak_exposure_tool(year: int) -> float:
    """Return the *peak exposure* (in billions) for the requested year.

    Note: This is mainly a distractor and is *not* required to answer the
    benchmark question, but it is exposed to mirror the full public API.

    Args:
        year: Calendar year (e.g. 2017).

    Returns:
        Peak exposure figure in billions of USD.
    """

    return get_peak_exposure(year)

# ---------------------------------------------------------------------------
# Public registry consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_metrics_by_category_tool,
    fetch_metric_id_tool,
    fetch_value_by_id_tool,
    compute_percentage_tool,
    # optional helpers ---------------------------------------------------
    get_metric_description_tool,
    list_all_categories_tool,
    get_peak_exposure_tool,
]
