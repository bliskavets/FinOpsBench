from __future__ import annotations

"""tool_proxy.py – exposes the *exact* same high-level helpers that exist in
`tools_augmented.py` but adapts them for the **smolagents** runtime by wrapping
each one with the `@_make_tool` decorator.

The module is intentionally thin: it simply imports the raw helper functions,
wraps them so that *smolagents* can auto-generate JSON schemas, and finally
aggregates them in the `TOOLS` list that `agent_runner.py` expects.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain helpers (not decorated)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    list_metric_names,
    find_metric_id,
    get_year_id,
    get_metric_value_by_ids,
    calculate_difference,
    average_metric,
    list_metrics_for_year,
)

# ---------------------------------------------------------------------------
# Decorated wrappers – these are the *actual* tools visible to the agent
# ---------------------------------------------------------------------------


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year recorded in the database, sorted ascending.

    Returns:
        List[int]: e.g. ``[2004, 2005, 2006]``.
    """

    return list_fiscal_years()


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return **all** metric names present in the database.

    Returns:
        List[str]: A list of metric names (includes irrelevant decoys).
    """

    return list_metric_names()


@_make_tool
def find_metric_id_tool(metric_name: str) -> int:
    """Resolve the internal *metric_id* corresponding to `metric_name`.

    Args:
        metric_name (str): The exact, case-sensitive metric name.

    Returns:
        int: Numeric identifier used internally by the database.
    """

    return find_metric_id(metric_name)


@_make_tool
def get_year_id_tool(fiscal_year: int) -> int:
    """Return the internal *year_id* for a given fiscal year.

    Args:
        fiscal_year (int): A fiscal year such as 2006.

    Returns:
        int: Internal identifier for that year.
    """

    return get_year_id(fiscal_year)


@_make_tool
def get_metric_value_by_ids_tool(year_id: int, metric_id: int) -> float:
    """Fetch the stored value for the pair `(year_id, metric_id)`.

    Args:
        year_id (int): ID obtained via :pyfunc:`get_year_id_tool`.
        metric_id (int): ID obtained via :pyfunc:`find_metric_id_tool`.

    Returns:
        float: The metric value stored in the database.
    """

    return get_metric_value_by_ids(year_id, metric_id)


@_make_tool
def calculate_difference_tool(newer_value: float, older_value: float) -> float:
    """Compute `newer_value − older_value`.

    Args:
        newer_value (float): More recent figure.
        older_value (float): Older figure.

    Returns:
        float: The arithmetic difference.
    """

    return calculate_difference(newer_value, older_value)


# ---------------------------------------------------------------------------
# Optional / distraction helpers (not required for the optimal solution)
# ---------------------------------------------------------------------------


@_make_tool
def average_metric_tool(metric_name: str) -> float:
    """Return the average value of a metric across every fiscal year.

    Args:
        metric_name (str): Metric whose average is desired.

    Returns:
        float: Average value.
    """

    return average_metric(metric_name)


@_make_tool
def list_metrics_for_year_tool(fiscal_year: int) -> Dict[str, Any]:
    """Return a mapping of every recorded metric for `fiscal_year`.

    Args:
        fiscal_year (int): Fiscal year of interest.

    Returns:
        Dict[str, Any]: ``{metric_name: value}`` mapping for that year.
    """

    return list_metrics_for_year(fiscal_year)


# ---------------------------------------------------------------------------
# Aggregate for import by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_fiscal_years_tool,
    list_metric_names_tool,
    find_metric_id_tool,
    get_year_id_tool,
    get_metric_value_by_ids_tool,
    calculate_difference_tool,
    average_metric_tool,
    list_metrics_for_year_tool,
]
