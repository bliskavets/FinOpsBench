from __future__ import annotations

"""tool_proxy.py
This module exposes the *exact* same public capabilities as those defined in
``tools_augmented.py`` but wraps them with the ``@tool`` decorator from the
*smolagents* library so that a ``ToolCallingAgent`` can invoke them.

Only thin adapters are created – all business logic continues to live in
``tools_augmented.py``.
"""

from typing import List, Dict, Union

from smolagents.tools import tool as _make_tool  # decorator that converts a
# plain Python callable into a smolagents *Tool* object.

from tools_augmented import (
    list_afudc_categories,
    search_afudc_categories,
    get_afudc_allowance,
    compute_percentage,
    format_as_percentage,
    # --- distractors (not needed for the main task, but exposed anyway) ---
    get_department_headcount,
    get_random_fin_metric,
)

###############################################################################
# Core tools required to solve the AFUDC percentage question
###############################################################################


@_make_tool
def list_afudc_categories_tool() -> List[Dict[str, str]]:
    """Return every AFUDC fund category available in the dataset.

    Returns:
        List[Dict[str, str]]: Each dictionary contains the keys ``code`` and
        ``full_name`` describing a single AFUDC category.
    """

    return list_afudc_categories()


@_make_tool
def search_afudc_categories_tool(keyword: str) -> List[str]:
    """Perform a case-insensitive substring search on AFUDC *full_name*.

    Args:
        keyword: A word or phrase such as "borrowed" or "other funds".

    Returns:
        A list of matching category codes (e.g. ["BORR"], ["OTHR"], or []).
    """

    return search_afudc_categories(keyword)


@_make_tool
def get_afudc_allowance_tool(year: int, category_code: str) -> float:
    """Retrieve the AFUDC allowance amount (in millions of USD).

    Args:
        year: Fiscal year of interest (e.g. 2015).
        category_code: Short code like "BORR" or "OTHR" (case-insensitive).

    Returns:
        Numeric allowance amount in millions of dollars.
    """

    return get_afudc_allowance(year, category_code)


@_make_tool
def compute_percentage_tool(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """Return ``(numerator / denominator) * 100``.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction.

    Returns:
        The raw percentage value (not formatted).
    """

    return compute_percentage(numerator, denominator)


@_make_tool
def format_as_percentage_tool(value: Union[int, float], decimals: int = 1) -> str:
    """Format a numeric value as a percentage string.

    Args:
        value: Raw percentage value, e.g. 61.538...
        decimals: Number of decimal places to include (default: 1).

    Returns:
        Formatted percentage with a trailing % sign, e.g. "61.5%".
    """

    return format_as_percentage(value, decimals)

###############################################################################
# Supplementary / distraction tools (not required for the optimal solution)
###############################################################################


@_make_tool
def get_department_headcount_tool(dept_code: str) -> int:
    """Return the current employee head-count for a department.

    Args:
        dept_code: Department code such as "ENG" or "FIN".

    Returns:
        Integer head-count of the requested department.
    """

    return get_department_headcount(dept_code)


@_make_tool
def get_random_fin_metric_tool(year: int, metric_name: str) -> float:
    """Fetch an unrelated financial metric (noise tool).

    Args:
        year: Fiscal year.
        metric_name: Name of the metric.

    Returns:
        Floating-point value of the metric – irrelevant to the main task.
    """

    return get_random_fin_metric(year, metric_name)

###############################################################################
# Export list expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_afudc_categories_tool,
    search_afudc_categories_tool,
    get_afudc_allowance_tool,
    compute_percentage_tool,
    format_as_percentage_tool,
    # Distractors
    get_department_headcount_tool,
    get_random_fin_metric_tool,
]
