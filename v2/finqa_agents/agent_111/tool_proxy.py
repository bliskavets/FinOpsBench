from __future__ import annotations

"""tool_proxy.py – Thin wrappers that expose helpers from ``tools_augmented.py``
via the ``@_make_tool`` decorator so that HuggingFace *smolagents* can call
them.  The list ``TOOLS`` is imported by ``agent_runner.py`` and therefore **must
only** contain fully-described callables that comply with the OpenAI
function-calling JSON-schema requirements.  Every function below includes a
complete *Args* / *Returns* section so that *smolagents* can auto-derive the
schema without errors.
"""

from typing import List, Dict, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_regions,
    list_available_metrics,
    get_region_id,
    get_metric_id,
    get_value_by_ids,
    get_values_for_metric,
    compute_growth_rate,
    get_avg_long_duration_advances,
    get_random_metric_value,
)

# ---------------------------------------------------------------------------
# Tool wrappers – each decorated function becomes an autonomous Tool object
# ---------------------------------------------------------------------------


@_make_tool
def list_available_regions_tool() -> List[str]:
    """Return all region codes present in the finance database.

    Returns:
        List[str]: Region codes such as ``["APAC", "EU", "NON_US", "TOTAL", "US"]``.
    """

    return list_available_regions()


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all metric names defined in the finance database.

    Returns:
        List[str]: Metric identifiers like ``["avg_short_duration_advances", ...]``.
    """

    return list_available_metrics()


@_make_tool
def get_region_id_tool(region_code: str) -> int:
    """Translate a *region code* to its internal surrogate key.

    Args:
        region_code (str): Human-readable code, e.g. ``"US"`` or ``"TOTAL"``.

    Returns:
        int: Numeric primary-key of the requested region.
    """

    return get_region_id(region_code)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a *metric name* to its internal identifier.

    Args:
        metric_name (str): Metric like ``"avg_short_duration_advances"``.

    Returns:
        int: Numeric primary-key of the requested metric.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_value_by_ids_tool(metric_id: int, region_id: int, year: int) -> float:
    """Fetch the numeric value (in millions) for the given composite key.

    Args:
        metric_id (int): ID obtained from ``get_metric_id_tool``.
        region_id (int): ID obtained from ``get_region_id_tool``.
        year (int): Calendar year, e.g. ``2013``.

    Returns:
        float: Requested figure expressed in millions of USD.
    """

    return get_value_by_ids(metric_id, region_id, year)


@_make_tool
def get_values_for_metric_tool(metric_name: str, region_code: str) -> Dict[int, float]:
    """Return a mapping of year → value for a metric/region pair.

    Args:
        metric_name (str): Metric to query.
        region_code (str): Region to query.

    Returns:
        Dict[int, float]: Keys are years, values are amounts in millions.
    """

    return get_values_for_metric(metric_name, region_code)


@_make_tool
def compute_growth_rate_tool(start_value: float, end_value: float) -> float:
    """Compute percentage growth from *start_value* to *end_value*.

    Args:
        start_value (float): Initial numeric value.
        end_value (float): Final numeric value.

    Returns:
        float: Growth expressed as a percentage (e.g., ``11.4`` → 11.4%).
    """

    return compute_growth_rate(start_value, end_value)


# ---------------------------- Distractor tools -----------------------------

@_make_tool
def get_avg_long_duration_advances_tool(year: int, region_code: str = "TOTAL") -> float:
    """Return average *long-duration* advances (distractor).

    Args:
        year (int): Calendar year.
        region_code (str, optional): Region code. Defaults to ``"TOTAL"``.

    Returns:
        float: Long-duration advance amount in millions of USD.
    """

    return get_avg_long_duration_advances(year, region_code)


@_make_tool
def get_random_metric_value_tool(year: int) -> Tuple[str, float]:
    """Return a random metric name and its TOTAL value for the given year.

    Args:
        year (int): Calendar year.

    Returns:
        Tuple[str, float]: ``(metric_name, value_in_millions)``.
    """

    return get_random_metric_value(year)


# ---------------------------------------------------------------------------
# List of tool objects expected by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_regions_tool,
    list_available_metrics_tool,
    get_region_id_tool,
    get_metric_id_tool,
    get_value_by_ids_tool,
    get_values_for_metric_tool,
    compute_growth_rate_tool,
    # Distractors
    get_avg_long_duration_advances_tool,
    get_random_metric_value_tool,
]