from __future__ import annotations

"""tool_proxy.py

A thin wrapper that exposes the *domain* helpers found in tools_augmented.py as
smolagents-compatible tools.  Each public helper is decorated with
@smolagents.tools.tool so that the agent used in *agent_runner.py* can discover
and call them.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_category_identifier,
    get_metric_value,
    calculate_percentage,
    list_all_categories,
    get_region_communities,
    get_units_for_category,
)

# ---------------------------------------------------------------------------
# smolagents tool wrappers – Google-style docstrings are required
# ---------------------------------------------------------------------------


@_make_tool
def resolve_category_identifier_tool(name_or_alias: str) -> int:  # noqa: D401
    """Return the internal identifier for a (possibly aliased) category.

    Args:
        name_or_alias: Text label such as "consolidated", "TOTAL", or an alias.

    Returns:
        The integer *id* for the category, or ``0`` if the label cannot be
        resolved.
    """

    cid = resolve_category_identifier(name_or_alias)
    return cid if cid is not None else 0


@_make_tool
def get_metric_value_tool(category_identifier: "int | str", metric_name: str) -> int:  # noqa: D401
    """Fetch a numeric *metric* (e.g. communities, units) for a category.

    Args:
        category_identifier: Either a canonical/alias text label **or** an
            already-resolved numeric identifier.
        metric_name: Name of the metric to retrieve (e.g. "communities").

    Returns:
        Integer value of the requested metric, or ``0`` if not found.
    """

    return get_metric_value(category_identifier, metric_name)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, precision: int = 2) -> str:  # noqa: D401
    """Format ``part / whole`` as a percentage string.

    Args:
        part: Numerator.
        whole: Denominator.
        precision: Number of decimal places to include (default 2).

    Returns:
        Percentage string like "55.12%".
    """

    return calculate_percentage(part, whole, precision)


@_make_tool
def list_all_categories_tool() -> List[str]:  # noqa: D401
    """List every canonical category name present in the database.

    Returns:
        A list of category names.
    """

    return list_all_categories()


@_make_tool
def get_region_communities_tool(region: str, category: str) -> int:  # noqa: D401
    """Return how many communities of *category* exist in *region*.

    Args:
        region: Geographic region (e.g. "South").
        category: Category label (e.g. "consolidated").

    Returns:
        Integer count, or ``0`` if none.
    """

    return get_region_communities(region, category)


@_make_tool
def get_units_for_category_tool(category: str) -> int:  # noqa: D401
    """Return the number of *units* for the given category.

    Args:
        category: Category label (e.g. "consolidated").

    Returns:
        Integer count of units, or ``0`` if not found.
    """

    return get_units_for_category(category)


# ---------------------------------------------------------------------------
# Public export used by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    resolve_category_identifier_tool,
    get_metric_value_tool,
    calculate_percentage_tool,
    list_all_categories_tool,
    get_region_communities_tool,
    get_units_for_category_tool,
]
