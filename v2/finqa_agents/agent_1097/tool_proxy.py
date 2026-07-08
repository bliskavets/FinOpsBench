from __future__ import annotations

"""tool_proxy.py
This module exposes the *exact* same tool-set that exists in tools_augmented.py,
wrapped with the `@tool` decorator from HuggingFace's **smolagents** package so
that `agent_runner.py` (and any other client) can import a single `TOOLS`
variable and pass it straight to a `ToolCallingAgent`.

The wrappers below are very thin: they simply forward the call to the real
implementation located in *tools_augmented.py*.  Full, explicit Google-style
Docstrings are provided so that *smolagents* can auto-generate JSON schemas for
function arguments and return types without ambiguity.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-exported business-logic helpers (the *real* implementations)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_metric_identifier,
    get_metric_canonical_name,
    list_metric_aliases,
    list_years_for_metric,
    get_annual_metric_amount,
    get_metric_category_name,
    list_metrics_in_category,
    get_quarterly_metric_average,
)

###############################################################################
# Tool wrappers – one thin wrapper per helper function
###############################################################################


@_make_tool
def resolve_metric_identifier_tool(name_or_alias: str) -> Optional[int]:
    """Return the internal ``metric_id`` associated with *name_or_alias*.

    Args:
        name_or_alias: Either the canonical metric name (e.g. "interest income")
            or any registered alias (e.g. "investment yield").  The comparison
            is case-insensitive.

    Returns:
        The integer ``metric_id`` if a match is found, otherwise ``None``.
    """
    return resolve_metric_identifier(name_or_alias)


@_make_tool
def get_metric_canonical_name_tool(metric_id: int) -> str:
    """Return the canonical (official) name for *metric_id*.

    Args:
        metric_id: Numerical identifier of the metric as stored in the DB.

    Returns:
        The canonical metric name string.
    """
    return get_metric_canonical_name(metric_id)


@_make_tool
def list_metric_aliases_tool(metric_id: int) -> List[str]:
    """List every registered alias for the supplied *metric_id*.

    Args:
        metric_id: Numerical identifier of the metric.

    Returns:
        Alphabetically-sorted list of alias strings (may be empty).
    """
    return list_metric_aliases(metric_id)


@_make_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """Return fiscal years that contain data for *metric_id*.

    Args:
        metric_id: Numerical identifier of the metric.

    Returns:
        An ascending list of fiscal year integers (e.g. ``[2006, 2007, 2008]``).
    """
    return list_years_for_metric(metric_id)


@_make_tool
def get_annual_metric_amount_tool(metric_id: int, fiscal_year: int) -> int:
    """Return the annual amount for ``metric_id`` in ``fiscal_year``.

    Args:
        metric_id: Numerical identifier for the metric.
        fiscal_year: Four-digit fiscal year (e.g. 2007).

    Returns:
        The amount in *millions* of USD for that metric / year.
    """
    return get_annual_metric_amount(metric_id, fiscal_year)


@_make_tool
def get_metric_category_name_tool(metric_id: int) -> str:
    """Return the high-level category to which *metric_id* belongs.

    Args:
        metric_id: Numerical identifier of the metric.

    Returns:
        The category name (e.g. "Investment Income").
    """
    return get_metric_category_name(metric_id)


@_make_tool
def list_metrics_in_category_tool(category_name: str) -> List[str]:
    """List all metric names that belong to *category_name*.

    Args:
        category_name: Category label (case-insensitive).

    Returns:
        Alphabetically-sorted list of canonical metric names in that category.
    """
    return list_metrics_in_category(category_name)


@_make_tool
def get_quarterly_metric_average_tool(metric_id: int, fiscal_year: int) -> float:
    """Return the average quarterly amount for *metric_id* in *fiscal_year*.

    Args:
        metric_id: Numerical identifier of the metric.
        fiscal_year: Fiscal year of interest.

    Returns:
        The arithmetic mean of the four quarterly figures (float, millions).
    """
    return get_quarterly_metric_average(metric_id, fiscal_year)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    resolve_metric_identifier_tool,
    get_metric_canonical_name_tool,
    list_metric_aliases_tool,
    list_years_for_metric_tool,
    get_annual_metric_amount_tool,
    get_metric_category_name_tool,
    list_metrics_in_category_tool,
    get_quarterly_metric_average_tool,
]
