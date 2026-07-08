from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the exact same finance-domain tools that exist in *tools_augmented.py*
so that *agent_runner.py* (which expects a global ``TOOLS`` list of
``smolagents`` Tool objects) can import and use them.

The pattern follows the positive example provided by the grading harness:

1.  Import the **pure Python** helper functions from *tools_augmented.py*.
2.  Wrap each helper with ``@_make_tool`` so that *smolagents* can build a
    JSON-schema for function calling.
3.  Collect the decorated callables into the exported ``TOOLS`` list.

Nothing in this file contains task-specific logic—the heavy lifting is still
performed inside *tools_augmented.py*.  This proxy merely adapts those
functions to the interface expected by *smolagents*.
"""

from typing import List

from tools_augmented import (
    lookup_year_id,
    lookup_metric_id,
    get_metric_value,
    compute_delta,
    compute_truncated_percentage,
    list_available_metrics,
    get_division_metric,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core, actually-useful tools
###############################################################################


@_make_tool
def lookup_year_id_tool(fiscal_year: int) -> int:  # noqa: D401 – simple helper
    """Return the surrogate key for a fiscal year.

    Args:
        fiscal_year: Calendar / fiscal year (e.g. ``2014``).

    Returns:
        Surrogate integer primary-key from the ``years`` dimension table.
    """

    return lookup_year_id(fiscal_year)


@_make_tool
def lookup_metric_id_tool(metric_name: str) -> int:  # noqa: D401 – simple helper
    """Return the surrogate key for a metric name.

    Args:
        metric_name: Case-insensitive financial metric (e.g. ``"atoi"``).

    Returns:
        Surrogate integer primary-key from the ``metrics`` dimension table.
    """

    return lookup_metric_id(metric_name)


@_make_tool
def get_metric_value_tool(year_id: int, metric_id: int) -> float:  # noqa: D401
    """Return the numeric value for a (year, metric) pair.

    Args:
        year_id: Identifier obtained from :pyfunc:`lookup_year_id_tool`.
        metric_id: Identifier obtained from :pyfunc:`lookup_metric_id_tool`.

    Returns:
        Metric value (float, usually representing millions of USD).
    """

    return get_metric_value(year_id, metric_id)


@_make_tool
def compute_delta_tool(later: float, earlier: float) -> float:  # noqa: D401
    """Arithmetic difference ``later − earlier``.

    Args:
        later: Value for the later period.
        earlier: Value for the base / earlier period.

    Returns:
        Signed numeric difference.
    """

    return compute_delta(later, earlier)


@_make_tool
def compute_truncated_percentage_tool(delta: float, base: float) -> float:  # noqa: D401
    """Convert a change into a percentage of *base*, truncating to one decimal.

    Args:
        delta: Numerator – absolute change.
        base: Denominator – base value (must be non-zero).

    Returns:
        Percentage change truncated (not rounded) to one decimal place.
    """

    return compute_truncated_percentage(delta, base)

###############################################################################
# Distraction / noise tools – not actually required for the optimal answer
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:  # noqa: D401 – simple helper
    """Return all metric names stored in the database (mostly irrelevant)."""

    return list_available_metrics()


@_make_tool
def get_division_metric_tool(division_name: str, year: int, metric: str) -> float:  # noqa: D401
    """Return a division-level metric.

    Args:
        division_name: Division label, e.g. ``"Aerospace"``.
        year: Fiscal year.
        metric: Metric name such as ``"sales"``.

    Returns:
        Floating-point value from the noise table.
    """

    return get_division_metric(division_name, year, metric)

###############################################################################
# Exported registry expected by *agent_runner.py*
###############################################################################

TOOLS = [
    lookup_year_id_tool,
    lookup_metric_id_tool,
    get_metric_value_tool,
    compute_delta_tool,
    compute_truncated_percentage_tool,
    # – decoys -------------------------------------------------------------
    list_available_metrics_tool,
    get_division_metric_tool,
]