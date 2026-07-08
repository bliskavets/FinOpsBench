from __future__ import annotations

"""tool_proxy.py – expose database helpers as *smolagents* tools.

This module wraps the relevant functions from ``tools_augmented.py`` with the
``@tool`` decorator provided by *smolagents*.  The decorated wrappers include
rich docstrings so that *smolagents* can auto-generate the JSON schema that the
OpenAI ToolCalling format requires.

The resulting decorated callables are collected in the global ``TOOLS`` list
so that *agent_runner.py* can simply do ``from tool_proxy import TOOLS``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_canonical_metric_names as _get_canonical_metric_names,
    resolve_metric_id as _resolve_metric_id,
    get_years_for_metric as _get_years_for_metric,
    get_metric_value as _get_metric_value,
    compute_percentage_change as _compute_percentage_change,
    get_stock_price_on as _get_stock_price_on,
)

###############################################################################
# Core tools – these are required for the agent to solve the task            #
###############################################################################


@_make_tool
def get_canonical_metric_names() -> List[str]:  # noqa: D401
    """Return the list of *canonical* metric names stored in the database.

    Args:
        None

    Returns:
        A list of strings.  Each string is the exact metric name that appears
        in the ``metrics.name`` column of the SQLite database.
    """

    return _get_canonical_metric_names()


@_make_tool
def resolve_metric_id(name_or_alias: str) -> Optional[int]:  # noqa: D401
    """Resolve *name_or_alias* (canonical name **or** alias) to a metric id.

    Args:
        name_or_alias: Human-readable text referring to a metric.  This can be
            the exact canonical metric name (e.g. "weighted average risk-free
            interest rate") or any registered alias (case-insensitive).

    Returns:
        The integer *metric_id* that uniquely identifies the metric inside the
        database, or ``None`` if the text cannot be resolved.
    """

    return _resolve_metric_id(name_or_alias)


@_make_tool
def get_years_for_metric(metric_id: int) -> List[int]:  # noqa: D401
    """List all fiscal years that have a recorded value for *metric_id*.

    Args:
        metric_id: The integer identifier returned by ``resolve_metric_id``.

    Returns:
        A list of integers representing the fiscal years for which that metric
        has stored values, e.g. ``[2006, 2007, 2008]``.
    """

    return _get_years_for_metric(metric_id)


@_make_tool
def get_metric_value(metric_id: int, year: int) -> float:  # noqa: D401
    """Fetch the numeric value for the (*metric_id*, *year*) pair.

    Args:
        metric_id: Integer id of the metric (see ``resolve_metric_id``).
        year: The fiscal year of interest (e.g. ``2008``).

    Returns:
        The stored numeric value.  For percentage-type metrics the value is
        already expressed as a plain number (e.g. ``2.58`` for 2.58 %).
    """

    return _get_metric_value(metric_id, year)


@_make_tool
def compute_percentage_change(new_value: float, old_value: float) -> float:  # noqa: D401
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The later (more recent) value.
        old_value: The earlier (baseline) value.

    Returns:
        The percentage change expressed as a signed float.  A negative result
        indicates a decrease; a positive result indicates an increase.
    """

    return _compute_percentage_change(new_value, old_value)

###############################################################################
# Distraction / auxiliary tool – *not* necessary for the optimal plan        #
###############################################################################


@_make_tool
def get_stock_price_on(date: str) -> float:  # noqa: D401
    """Return the (synthetic) closing stock price for *date*.

    Args:
        date: ISO-8601 date string in the form ``YYYY-MM-DD``.

    Returns:
        The floating-point closing price stored in the database for that date.
        If the date is absent, the underlying helper raises ``ValueError``.
    """

    return _get_stock_price_on(date)

###############################################################################
# Aggregate list for agent_runner.py                                         #
###############################################################################

TOOLS = [
    get_canonical_metric_names,
    resolve_metric_id,
    get_years_for_metric,
    get_metric_value,
    compute_percentage_change,
    get_stock_price_on,  # noise
]
