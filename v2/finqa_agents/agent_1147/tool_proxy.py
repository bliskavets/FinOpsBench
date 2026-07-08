from __future__ import annotations

"""Proxy module that exposes the available tools to *smolagents*.

The file is intentionally lightweight: it simply wraps the helper functions
implemented in ``tools_augmented.py`` with the ``@_make_tool`` decorator and
collects them into the TOOLS list expected by ``agent_runner.py``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (raw functions)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id_by_name,
    get_metric_value,
    list_available_years_for_category,
    list_all_category_names,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# Decorated wrappers – smolagents converts their signatures/docstrings to JSON
# ---------------------------------------------------------------------------


@_make_tool
def get_category_id_by_name_tool(category_name: str) -> Optional[int]:
    """Return the internal **numeric identifier** (``category_id``) for an
    ownership category.

    Args:
        category_name: Human-readable ownership category such as
            "unconsolidated", "consolidated", or "total" (case-insensitive).

    Returns:
        The corresponding ``category_id`` stored in the database, or ``None``
        if the supplied *category_name* does not exist.
    """

    return get_category_id_by_name(category_name)


@_make_tool
def get_metric_value_tool(category_id: int, metric: str, year: int) -> Optional[int]:
    """Fetch a **metric value** for a given ownership *category* and *year*.

    Args:
        category_id: Numeric identifier obtained from
            ``get_category_id_by_name_tool``.
        metric: Name of the metric to retrieve – e.g. "units" or
            "communities".
        year: Fiscal/reporting year (e.g. 2018).

    Returns:
        The integer value of the requested metric, or ``None`` if the tuple is
        absent from the database.
    """

    return get_metric_value(category_id, metric, year)


@_make_tool
def list_available_years_for_category_tool(category_name: str) -> List[int]:
    """List every year for which *any* metric exists for the given category.

    Args:
        category_name: Ownership category in human-readable form.

    Returns:
        A sorted list of integer years.  An empty list indicates no data for
        the specified category.
    """

    return list_available_years_for_category(category_name)


@_make_tool
def list_all_category_names_tool() -> List[str]:
    """Return **all** ownership category names present in the database.

    Args:
        None

    Returns:
        Alphabetically-sorted list of category names.
    """

    return list_all_category_names()


@_make_tool
def compute_percentage_tool(numerator: int, denominator: int, decimals: int = 2) -> str:
    """Convert *numerator / denominator* into a percentage string.

    Args:
        numerator: The numerator of the fraction.
        denominator: The denominator of the fraction (must be non-zero).
        decimals: Number of decimal places to round to (default: 2).

    Returns:
        Percentage string such as "12.34%".
    """

    return compute_percentage(numerator, denominator, decimals)


# ---------------------------------------------------------------------------
# Public export expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_category_id_by_name_tool,
    get_metric_value_tool,
    list_available_years_for_category_tool,
    list_all_category_names_tool,
    compute_percentage_tool,
]
