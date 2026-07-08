from __future__ import annotations

"""
Tool-proxy module exposing the domain-specific helpers from *tools_augmented.py*
through the @_make_tool decorator so that they can be consumed by HuggingFace’s
*smolagents* library.

The set of tools mirrored here must stay **identical** (in signature and
semantics) to those declared in *tools_augmented.py*.  We simply wrap each
function so that smolagents can auto-generate JSON schemas and manage the tool
invocations.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw implementations
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_risk_categories as _list_risk_categories_impl,
    get_global_var_for_category_and_year as _get_global_var_for_category_and_year_impl,
    get_all_global_var_for_category as _get_all_global_var_for_category_impl,
    get_regional_breakdown as _get_regional_breakdown_impl,
    get_random_desk_var_sample as _get_random_desk_var_sample_impl,
    compute_percentage_change as _compute_percentage_change_impl,
)

# ---------------------------------------------------------------------------
# smolagents-compatible wrappers
# ---------------------------------------------------------------------------


@_make_tool
def list_risk_categories() -> List[str]:
    """Return every risk-category name present in the synthetic database.

    Returns:
        List[str]: Alphabetically-sorted list of risk-category names (e.g.,
        "interest rates").
    """

    return _list_risk_categories_impl()


@_make_tool
def get_global_var_for_category_and_year(category: str, year: int) -> float:
    """Fetch the firm-wide Average Daily VaR (USD millions) for *category*/*year*.

    Args:
        category (str): Risk category (case-insensitive), e.g., "interest rates".
        year (int): Fiscal year, e.g., 2017.

    Returns:
        float: Average Daily VaR in millions of USD.
    """

    return _get_global_var_for_category_and_year_impl(category, year)


@_make_tool
def get_all_global_var_for_category(category: str) -> Dict[int, float]:
    """Return a mapping {year → Average Daily VaR} for a single risk category.

    Args:
        category (str): Risk category name.

    Returns:
        Dict[int, float]: Dictionary where keys are years and values are VaR
        figures in USD millions.
    """

    return _get_all_global_var_for_category_impl(category)


@_make_tool
def get_regional_breakdown(category: str, year: int) -> Dict[str, float]:
    """Provide regional Average Daily VaR numbers for a category/year pair.

    Args:
        category (str): Risk category name.
        year (int): Fiscal year.

    Returns:
        Dict[str, float]: Mapping {region_code → Average Daily VaR in USD
        millions}.
    """

    return _get_regional_breakdown_impl(category, year)


@_make_tool
def get_random_desk_var_sample(category: str, year: int, n: int = 5) -> List[float]:
    """Return *n* random desk-level daily VaR observations (decoy helper).

    Args:
        category (str): Risk category name.
        year (int): Fiscal year.
        n (int, optional): Number of observations to return (default 5).

    Returns:
        List[float]: List of length ≤ *n* containing VaR amounts.
    """

    return _get_random_desk_var_sample_impl(category, year, n)


@_make_tool
def compute_percentage_change(old: float, new: float) -> str:
    """Compute the percentage change from *old* to *new* and format as a string.

    Args:
        old (float): Baseline value.
        new (float): New value to compare against *old*.

    Returns:
        str: Whole-number percentage string with a trailing '%', e.g., "-11%".
    """

    return _compute_percentage_change_impl(old, new)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_risk_categories,
    get_global_var_for_category_and_year,
    get_all_global_var_for_category,
    get_regional_breakdown,
    get_random_desk_var_sample,
    compute_percentage_change,
]
