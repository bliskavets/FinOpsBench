from __future__ import annotations
"""tool_proxy.py – Thin wrappers that expose the domain helpers contained in
``tools_augmented.py`` to the *smolagents* runtime.

Every wrapper is decorated with ``@_make_tool`` so that *smolagents* can derive
its JSON schema automatically from the function signature **and** the Google-
style docstring.  Therefore **each** argument appearing in the signature **must
also** be documented inside an ``Args:`` section; otherwise the decorator will
raise a ``DocstringParsingException`` (this is what happened in the previous
failed run).
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic helpers (live in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_metric_alias,
    get_metric_id,
    list_metrics,
    list_years_for_metric,
    get_metric_value,
    get_random_metric_value,
    compute_average,
)

###############################################################################
# Individual tool wrappers
###############################################################################


@_make_tool
def resolve_metric_alias_tool(alias: str) -> str:
    """Return the canonical metric name that corresponds to *alias*.

    Args:
        alias: The alias appearing in narrative text, e.g.
            ``"income_tax_benefit_realized"``.

    Returns:
        The canonical, human-readable name stored in the database, e.g.
        ``"income tax benefit realized"``.
    """

    return resolve_metric_alias(alias)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Convert a canonical metric name to its internal numeric id.

    Args:
        metric_name: Canonical metric name such as
            ``"income tax benefit realized"``.

    Returns:
        Integer primary-key *metric_id* that uniquely identifies the metric in
        the database.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """List all fiscal years that have a value recorded for *metric_id*.

    Args:
        metric_id: The numeric identifier obtained from
            ``get_metric_id_tool``.

    Returns:
        A list of fiscal years (ascending order) containing a value for the
        specified metric.
    """

    return list_years_for_metric(metric_id)


@_make_tool
def get_metric_value_tool(year: int, metric_id: int) -> float:
    """Fetch the value of *metric_id* for a given fiscal *year*.

    Args:
        year: Fiscal year of interest (e.g. ``2018``).
        metric_id: Numeric id obtained from ``get_metric_id_tool``.

    Returns:
        The metric value (``float``) for the specified (year, metric_id)
        pair.
    """

    return get_metric_value(year, metric_id)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of *values*.

    Args:
        values: A non-empty list of numeric values.

    Returns:
        The arithmetic mean of the supplied numbers.
    """

    return compute_average(values)


@_make_tool
def list_metrics_tool() -> List[str]:
    """Return all canonical metric names stored in the database.

    Args:
        None

    Returns:
        Alphabetically-sorted list of metric names.
    """

    return list_metrics()


@_make_tool
def get_random_metric_value_tool(year: int) -> Tuple[str, float]:
    """Return a random (metric_name, value) pair for the given fiscal *year*.

    This helper is mostly a *decoy* that increases the search space for the
    agent and is **not** required for the optimal solution path.

    Args:
        year: Fiscal year from which a random metric/value will be drawn.

    Returns:
        A tuple ``(metric_name, value)`` randomly selected for the supplied
        year.
    """

    return get_random_metric_value(year)


###############################################################################
# Public registry – imported by agent_runner.py
###############################################################################

TOOLS = [
    resolve_metric_alias_tool,
    get_metric_id_tool,
    list_years_for_metric_tool,
    get_metric_value_tool,
    compute_average_tool,
    list_metrics_tool,
    get_random_metric_value_tool,
]
