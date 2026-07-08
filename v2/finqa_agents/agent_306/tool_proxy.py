from __future__ import annotations

"""tool_proxy.py
A thin proxy that exposes the domain-specific helper functions in
``tools_augmented.py`` as *smolagents* compatible tools so that
``agent_runner.py`` can import them via the ``TOOLS`` list.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool  # smolagents tool decorator

# ---------------------------------------------------------------------------
# Re-export the business-logic functions from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_metric_names,
    resolve_canonical_metric_name,
    get_metric_value,
    list_available_years,
    get_metric_category,
    calculate_percentage_change,
    fetch_random_metric_example,
)

###############################################################################
# Wrapped tool functions – Each has an explicit docstring so that smolagents
# can automatically derive JSON schemas for the LLM.
###############################################################################


@_make_tool
def search_metric_names_tool(keyword: str) -> List[str]:
    """Search canonical metric names *and* aliases for a given keyword.

    Args:
        keyword: Sub-string to look for (case-insensitive), e.g. "net earnings".

    Returns:
        A list of matching names or aliases.  Returns an empty list when no
        matches are found.
    """

    return search_metric_names(keyword)


@_make_tool
def resolve_canonical_metric_name_tool(name_or_alias: str) -> str:
    """Resolve *name_or_alias* (either canonical name or alias) to its canonical metric name.

    Args:
        name_or_alias: A canonical metric name or one of its aliases.

    Returns:
        The official canonical metric name.
    """

    return resolve_canonical_metric_name(name_or_alias)


@_make_tool
def get_metric_value_tool(metric_name: str, fiscal_year: int) -> float:
    """Return the numeric value (in millions) for *metric_name* in *fiscal_year*.

    Args:
        metric_name: Canonical metric name.
        fiscal_year: Fiscal year of interest, e.g. 2018.

    Returns:
        The metric value expressed in millions of USD.
    """

    return get_metric_value(metric_name, fiscal_year)


@_make_tool
def list_available_years_tool(metric_name: str) -> List[int]:
    """List fiscal years that have data for *metric_name*.

    Args:
        metric_name: Canonical metric name.

    Returns:
        Sorted list of fiscal years (integers).
    """

    return list_available_years(metric_name)


@_make_tool
def get_metric_category_tool(metric_name: str) -> str:
    """Return the category (e.g., "profit", "revenue") for *metric_name*.

    Args:
        metric_name: Canonical metric name.

    Returns:
        Category label, or "unknown" if not categorised.
    """

    return get_metric_category(metric_name)


@_make_tool
def calculate_percentage_change_tool(previous_value: float, new_value: float) -> float:
    """Compute percentage change between *previous_value* and *new_value*.

    Args:
        previous_value: Baseline value (denominator).
        new_value: New value (numerator in the difference).

    Returns:
        Percentage change expressed as a float (e.g., 12.5 for +12.5 %).
    """

    return calculate_percentage_change(previous_value, new_value)


@_make_tool
def fetch_random_metric_example_tool() -> Tuple[str, float]:
    """Return a random (metric_name, value) pair from the database.

    Args:
        None

    Returns:
        Tuple of ``(metric_name, value_millions)`` selected at random.
    """

    return fetch_random_metric_example()


# ---------------------------------------------------------------------------
# List of tools consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    search_metric_names_tool,
    resolve_canonical_metric_name_tool,
    get_metric_value_tool,
    list_available_years_tool,
    get_metric_category_tool,
    calculate_percentage_change_tool,
    fetch_random_metric_example_tool,
]

__all__ = ["TOOLS"]