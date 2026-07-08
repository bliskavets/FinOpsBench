from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the public helpers defined in *tools_augmented.py* as proper
*smolagents* Tool objects.  Each wrapper below is a **thin** pass-through to
its underlying implementation – its only purpose is to attach the metadata
that *smolagents* expects via the ``@tool`` decorator.

NOTE – The *smolagents* JSON-schema generator is strict about docstrings: every
argument **must** be documented in an ``Args:`` section (and a ``Returns:``
section is strongly recommended).  Missing descriptions will raise a
``DocstringParsingException`` during import time.  The docstrings below satisfy
those requirements.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Underlying implementation functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    search_categories_by_keyword,
    get_available_years_for_category,
    list_metric_types,
    get_metric_value,
    sum_metric_values,
    get_category_metadata,
)

# ---------------------------------------------------------------------------
#  Thin wrappers that convert the plain functions into *smolagents* tools
# ---------------------------------------------------------------------------


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return the names of **all** investment categories stored in the DB.

    Args:
    Returns:
        Alphabetically sorted list with every category name present.
    """

    return list_all_categories()


@_make_tool
def search_categories_by_keyword_tool(keyword: str) -> List[str]:
    """Search for category names that contain a *keyword* (case-insensitive).

    Args:
        keyword: Sub-string that must appear somewhere in the category name.

    Returns:
        List of category names containing *keyword* (may be empty).
    """

    return search_categories_by_keyword(keyword)


@_make_tool
def get_available_years_for_category_tool(category: str) -> List[int]:
    """Return the fiscal years for which **any** metrics exist for *category*.

    Args:
        category: Exact category name returned by ``list_all_categories``.

    Returns:
        Sorted list of calendar years (e.g., ``[2014, 2015, 2016]``).
    """

    return get_available_years_for_category(category)


@_make_tool
def list_metric_types_tool(category: str, year: int) -> List[str]:
    """List all metric-type strings stored for the (*category*, *year*) pair.

    Args:
        category: Exact category name.
        year: Four-digit calendar year (e.g., 2015).

    Returns:
        Alphabetically sorted list of metric types, e.g. ``["fx_impact", "market_change"]``.
    """

    return list_metric_types(category, year)


@_make_tool
def get_metric_value_tool(category: str, year: int, metric_type: str) -> int:
    """Fetch the numeric value for a specific (*category*, *year*, *metric_type*).

    Args:
        category: Investment category name.
        year: Calendar year (e.g., 2015).
        metric_type: Type of metric to retrieve – e.g. ``"market_change"``.

    Returns:
        Metric value expressed in **millions** of U.S. dollars (can be negative).
    """

    return get_metric_value(category, year, metric_type)


@_make_tool
def sum_metric_values_tool(category: str, year: int, metric_types: List[str]) -> int:
    """Return the arithmetic **sum** of several metric values.

    Args:
        category: Category name.
        year: Calendar year.
        metric_types: Sequence of metric-type strings to add together.

    Returns:
        Sum of the requested metric values (may be negative).
    """

    return sum_metric_values(category, year, metric_types)


@_make_tool
def get_category_metadata_tool(category: str) -> Dict[str, str]:
    """Return descriptive metadata (noise) for *category*.

    Args:
        category: Category name.

    Returns:
        Dictionary with keys ``product_group``, ``risk_profile``, and ``region``.
    """

    return get_category_metadata(category)


# ---------------------------------------------------------------------------
#  Public list consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_categories_tool,
    search_categories_by_keyword_tool,
    get_available_years_for_category_tool,
    list_metric_types_tool,
    get_metric_value_tool,
    sum_metric_values_tool,
    get_category_metadata_tool,
]
