from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose every helper in *tools_augmented.py* as a smolagents-compatible
`Tool` object so that **agent_runner.py** can import the list `TOOLS`.

The only thing we do here is wrap each real function with
`@smolagents.tools.tool`.  The accompanying docstrings **must** follow the
Google-style (or Numpy) convention so that *smolagents* can automatically
extract a JSON schema for the function’s arguments.  Failing to give an
explicit description for every parameter triggers a
`DocstringParsingException` – which is exactly what happened in the previous
attempt.  This version fixes that by providing full *Args* / *Returns*
sections for every wrapper.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Real business-logic lives in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    resolve_metric_alias,
    get_metric_id,
    get_yearly_metric,
    compute_percentage_change,
    get_country_metric,
    list_countries,
)

# ---------------------------------------------------------------------------
# Thin wrapper helpers – docstrings include explicit *Args* / *Returns*
# ---------------------------------------------------------------------------


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every canonical metric name stored in the MetricCatalog table.

    Args:
        None
    Returns:
        List[str]: Alphabetically sorted list of metric names.
    """

    return list_available_metrics()


@_make_tool
def resolve_metric_alias_tool(alias: str) -> Optional[str]:
    """Resolve an alias to its canonical metric name.

    Args:
        alias (str): A possible alias (case-insensitive), e.g. "rfr".

    Returns:
        Optional[str]: Canonical metric name if the alias exists, otherwise
        ``None``.
    """

    return resolve_metric_alias(alias)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a canonical metric name to its internal *metric_id* key.

    Args:
        metric_name (str): The exact canonical name as stored in the
            *MetricCatalog* table, e.g. "Risk-Free Interest Rate".

    Returns:
        int: Unique ``metric_id`` corresponding to *metric_name*.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_yearly_metric_tool(metric_id: int, year: int) -> float:
    """Fetch the numeric value for (metric_id, year) from YearlyMetric.

    Args:
        metric_id (int): Internal identifier obtained from
            `get_metric_id_tool`.
        year (int): Calendar year of interest, e.g. 2005.

    Returns:
        float: Stored numeric value.
    """

    return get_yearly_metric(metric_id, year)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* → *new_value*.

    Args:
        old_value (float): The reference value (denominator).
        new_value (float): The new value (numerator).

    Returns:
        float: Percentage change computed as ``((new−old)/old) × 100``.
    """

    return compute_percentage_change(old_value, new_value)


# ------------------------------ Supplementary ------------------------------


@_make_tool
def get_country_metric_tool(country_code: str, metric_name: str, year: int) -> Optional[float]:
    """Retrieve a yearly metric value for a specific country.

    Args:
        country_code (str): ISO country code, e.g. "US".
        metric_name (str): Canonical metric name (case sensitive).
        year (int): Calendar year.

    Returns:
        Optional[float]: Metric value if present, else ``None``.
    """

    return get_country_metric(country_code, metric_name, year)


@_make_tool
def list_countries_tool() -> List[str]:
    """Return all country codes present in the *Country* table.

    Args:
        None
    Returns:
        List[str]: ISO country codes sorted alphabetically.
    """

    return list_countries()


# ---------------------------------------------------------------------------
# Public export – this is what agent_runner.py imports
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_metrics_tool,
    resolve_metric_alias_tool,
    get_metric_id_tool,
    get_yearly_metric_tool,
    compute_percentage_change_tool,
    get_country_metric_tool,
    list_countries_tool,
]
