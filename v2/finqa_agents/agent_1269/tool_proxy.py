from __future__ import annotations

"""tool_proxy.py

This module exposes the exact same tool set defined in *tools_augmented.py*
so that it can be consumed by the generic runner (*agent_runner.py*) that
expects a variable called ``TOOLS`` holding a list of *smolagents*-compatible
Tool objects.

Each raw helper function coming from *tools_augmented.py* is wrapped with the
``@smolagents.tools.tool`` decorator (imported here under the alias
``_make_tool``).  The decorator converts a plain Python callable into the
`Tool` object required by *smolagents*.

IMPORTANT:  Every wrapper’s docstring enumerates **all** of its parameters –
this is mandatory for *smolagents* to be able to derive a JSON schema for
OpenAI tool calling.
"""

from typing import List, Dict

# ---------------------------------------------------------------------------
# Underlying domain-specific helpers (raw functions).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    get_metric_id_by_name,
    list_years_for_metric,
    get_metric_value,
    compute_average,
    # Distractors – included to mirror the full environment
    get_total_revenue_for_year,
    get_quarter_ids_for_year,
    get_quarterly_metric_value,
    get_interest_income_breakdown,
)

# Decorator that turns a function into a *smolagents* Tool object
from smolagents.tools import tool as _make_tool

###############################################################################
# Core wrappers (needed for the shortest correct reasoning chain)             #
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the names of all metrics stored in the synthetic database.

    Args:
        None

    Returns:
        A list of metric names such as ``["ebitda", "interest_income", ...]``.
    """

    return list_available_metrics()


@_make_tool
def get_metric_id_by_name_tool(metric_name: str) -> int:
    """Resolve a human-readable metric name to its internal integer ID.

    Args:
        metric_name: The metric’s name (e.g. ``"interest_income"``).

    Returns:
        The primary-key value used inside the ``metrics`` table.
    """

    return get_metric_id_by_name(metric_name)


@_make_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """List all fiscal years for which *metric_id* has a recorded value.

    Args:
        metric_id: Integer ID previously obtained from
            ``get_metric_id_by_name_tool``.

    Returns:
        A sorted list of years, e.g. ``[2016, 2017, 2018]``.
    """

    return list_years_for_metric(metric_id)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:
    """Retrieve the annual amount (in millions of USD) for a metric/year pair.

    Args:
        metric_id: Integer ID for the metric of interest.
        year:      Fiscal year (e.g. ``2018``) whose value is requested.

    Returns:
        Numeric amount expressed in millions of USD.
    """

    return get_metric_value(metric_id, year)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of the supplied list of numbers.

    Args:
        values: A non-empty list of floats.

    Returns:
        The average of *values*.
    """

    return compute_average(values)

###############################################################################
# Distractor / supplementary wrappers – increase search space complexity.     #
###############################################################################


@_make_tool
def get_total_revenue_for_year_tool(year: int) -> float:
    """Return total revenue for the specified fiscal year (distractor).

    Args:
        year: Fiscal year (e.g. ``2017``).

    Returns:
        Revenue in millions of USD.
    """

    return get_total_revenue_for_year(year)


@_make_tool
def get_quarter_ids_for_year_tool(year: int) -> List[int]:
    """List the quarter identifiers that belong to a particular fiscal year.

    Args:
        year: Fiscal year for which quarter IDs are requested.

    Returns:
        List of integer ``quarter_id`` values, e.g. ``[101, 102, 103, 104]``.
    """

    return get_quarter_ids_for_year(year)


@_make_tool
def get_quarterly_metric_value_tool(metric_id: int, quarter_id: int) -> float:
    """Retrieve a quarterly amount for the given metric / quarter pair.

    Args:
        metric_id: Internal metric ID.
        quarter_id: ID of the quarter obtained from
            ``get_quarter_ids_for_year_tool``.

    Returns:
        The amount expressed in millions of USD.
    """

    return get_quarterly_metric_value(metric_id, quarter_id)


@_make_tool
def get_interest_income_breakdown_tool(year: int) -> Dict[str, float]:
    """Provide a domestic/foreign breakdown of interest income (distractor).

    Args:
        year: Fiscal year whose breakdown is requested.

    Returns:
        A mapping from source label (e.g. ``"domestic"``) to amount in
        millions of USD.
    """

    return get_interest_income_breakdown(year)

###############################################################################
# Public export consumed by *agent_runner.py*                                 #
###############################################################################

TOOLS = [
    # Essential tools
    list_available_metrics_tool,
    get_metric_id_by_name_tool,
    list_years_for_metric_tool,
    get_metric_value_tool,
    compute_average_tool,
    # Distractors
    get_total_revenue_for_year_tool,
    get_quarter_ids_for_year_tool,
    get_quarterly_metric_value_tool,
    get_interest_income_breakdown_tool,
]
