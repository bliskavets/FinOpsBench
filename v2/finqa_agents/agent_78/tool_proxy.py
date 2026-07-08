from __future__ import annotations

"""tool_proxy.py
Expose *smolagents*-compatible Tool objects that wrap the helper functions
shipped in ``tools_augmented.py``.  The ``agent_runner.py`` script simply does

    from tool_proxy import TOOLS

therefore this module must define a public list called ``TOOLS`` containing
all callable `Tool` objects the agent may invoke during its reasoning.

Each wrapper is created with the ``@tool`` decorator from *smolagents* which
expects well-formed docstrings so that it can automatically build the JSON
schema that describes the tool’s signature.  **Every argument must be
explicitly documented** or *smolagents* will raise an exception at import time.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying helper functions (real business logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metric_types,
    get_metric_type_id,
    list_years_for_metric,
    get_metric_amount,
    compute_average,
    # —— distractors / additional utilities ——
    compute_median,
    list_years,
    get_random_metric_amount,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def list_metric_types_tool() -> List[str]:
    """Return every metric type stored inside the finance database.

    Returns:
        A list containing the names of all metric types present in the DB –
        e.g. ``["additions", "deductions", "revenues", ...]`` – sorted
        alphabetically.
    """

    return list_metric_types()


@_make_tool
def get_metric_type_id_tool(metric_name: str) -> int:
    """Translate a *metric name* into its internal numeric identifier.

    Args:
        metric_name: The human-readable metric name (case-insensitive), for
            example ``"additions"`` or ``"revenues"``.

    Returns:
        The integer ID that uniquely identifies *metric_name* inside the
        database.  A ``ValueError`` is raised if the metric does not exist.
    """

    return get_metric_type_id(metric_name)


@_make_tool
def list_years_for_metric_tool(metric_name: str) -> List[int]:
    """List the fiscal years that contain at least one record for *metric_name*.

    Args:
        metric_name: Name of the metric of interest (e.g. ``"additions"``).

    Returns:
        A list of fiscal years (integers) ordered in ascending order where the
        supplied metric is present.
    """

    return list_years_for_metric(metric_name)


@_make_tool
def get_metric_amount_tool(year: int, metric_name: str) -> int:
    """Retrieve the amount recorded for a (year, metric) pair.

    Args:
        year: Fiscal year to query, for example ``2008``.
        metric_name: Metric name to retrieve, for example ``"additions"``.

    Returns:
        Whole-dollar integer amount stored in the database for the requested
        pair.  If no data exists a ``ValueError`` is raised.
    """

    return get_metric_amount(year, metric_name)


@_make_tool
def compute_average_tool(values: List[int]) -> float:
    """Compute the arithmetic mean of a list of numeric values.

    Args:
        values: List of integer numbers to average.  The list must not be empty.

    Returns:
        The arithmetic mean expressed as a floating-point number.
    """

    return compute_average(values)


# ---------------------------------------------------------------------------
# Extra / distraction tools – **not needed** for the optimal reasoning path
# ---------------------------------------------------------------------------


@_make_tool
def compute_median_tool(values: List[int]) -> float:
    """Return the median of *values* (supplied mainly as a decoy).

    Args:
        values: List of numeric values.

    Returns:
        The statistical median of the provided list.
    """

    return compute_median(values)


@_make_tool
def list_years_tool() -> List[int]:
    """Return **all** fiscal years present in the database.

    Returns:
        A list of fiscal years (integers) ordered in ascending sequence.
    """

    return list_years()


@_make_tool
def get_random_metric_amount_tool(year: int) -> int:
    """Return a *random* metric amount for the given fiscal year (decoy).

    Args:
        year: Fiscal year from which to sample a random metric amount.

    Returns:
        A randomly chosen integer amount corresponding to any metric recorded
        for the specified year.
    """

    return get_random_metric_amount(year)


# ---------------------------------------------------------------------------
# Public registry consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_metric_types_tool,
    get_metric_type_id_tool,
    list_years_for_metric_tool,
    get_metric_amount_tool,
    compute_average_tool,
    # –– distractors ––
    compute_median_tool,
    list_years_tool,
    get_random_metric_amount_tool,
]
