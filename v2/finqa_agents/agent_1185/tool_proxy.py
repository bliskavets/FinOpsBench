from __future__ import annotations

"""
tool_proxy.py
-------------
Expose the exact same finance-domain helpers that live in *tools_augmented.py*
so that external code can simply do

    from tool_proxy import TOOLS

and obtain a list of fully-described *smolagents* `Tool` objects.  Every
function is wrapped with `@smolagents.tools.tool` and its docstring follows the
"Args / Returns" convention that *smolagents* uses to auto-generate the JSON
schema required for function-calling.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-export the underlying business-logic from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_product_names,
    list_ratings_for_product_year,
    is_rating_junk,
    get_exposure_percentage,
    get_average_product_exposure_for_year,
    list_investment_grade_ratings,
)

###############################################################################
# Primary – essential for solving the task                                   #
###############################################################################

@_make_tool
def get_product_names_tool() -> List[str]:
    """Return every product stored in the synthetic finance database.

    Args:
    Returns:
        List[str]: A list containing each distinct product name sorted
        alphabetically.
    """
    return get_product_names()


@_make_tool
def list_ratings_for_product_year_tool(product_name: str, year: int) -> List[str]:
    """List every ratings bucket that appears for *product_name* in *year*.

    Args:
        product_name (str): Exact product name (case-insensitive match).
        year (int): Fiscal year of interest (e.g. ``2017``).

    Returns:
        List[str]: Distinct rating labels recorded for that product/year,
        sorted alphabetically.
    """
    return list_ratings_for_product_year(product_name, year)


@_make_tool
def is_rating_junk_tool(rating_label: str) -> bool:
    """Determine whether a rating bucket is considered junk (< BBB-).

    Args:
        rating_label (str): Rating bucket label exactly as it appears in the
            database – for example ``"bb+/ba1 to b-/b3"``.

    Returns:
        bool: ``True`` if the bucket is classified as junk, otherwise ``False``.
    """
    return is_rating_junk(rating_label)


@_make_tool
def get_exposure_percentage_tool(
    product_name: str, rating_label: str, year: int
) -> Union[int, float]:
    """Fetch the exposure percentage for a single bucket / product / year.

    Args:
        product_name (str): Product whose exposure is being queried.
        rating_label (str): Rating bucket label (exact match required).
        year (int): Fiscal year, e.g. ``2017``.

    Returns:
        int | float: Numeric exposure percentage stored in the database.
    """
    return get_exposure_percentage(product_name, rating_label, year)

###############################################################################
# Supplementary – not strictly needed but made available                     #
###############################################################################

@_make_tool
def get_average_product_exposure_for_year_tool(year: int) -> float:
    """Return the average exposure percentage across all products/buckets.

    Args:
        year (int): Fiscal year whose overall average should be computed.

    Returns:
        float: Arithmetic mean of every ``pct_of_total`` entry for *year*.
    """
    return get_average_product_exposure_for_year(year)


@_make_tool
def list_investment_grade_ratings_tool() -> List[str]:
    """Return every rating bucket that is *not* classified as junk.

    Args:
    Returns:
        List[str]: Rating labels where ``is_junk == 0`` (investment-grade).
    """
    return list_investment_grade_ratings()

###############################################################################
# Public export                                                              #
###############################################################################

TOOLS = [
    get_product_names_tool,
    list_ratings_for_product_year_tool,
    is_rating_junk_tool,
    get_exposure_percentage_tool,
    get_average_product_exposure_for_year_tool,
    list_investment_grade_ratings_tool,
]
