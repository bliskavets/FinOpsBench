from __future__ import annotations

"""tool_proxy.py – expose *smolagents*-compatible wrappers around the
helper functions defined in `tools_augmented.py`.

`agent_runner.py` will import the `TOOLS` list from this module and feed it to
`smolagents.ToolCallingAgent`.  Therefore every callable in `TOOLS` *must* be
wrapped with the `@tool` decorator from *smolagents* **and** have a fully
specified docstring (with parameter descriptions) so that *smolagents* can
construct a JSON schema for each function.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic helpers (actual work happens here)                           
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_product_category_id,
    get_region_id,
    get_global_metric_millions,
    get_regional_sales_billion,
    convert_billions_to_millions,
    calculate_percentage,
    list_available_product_categories,
    list_regions,
    get_random_metric_value,
)

###############################################################################
# 1️⃣  Core tools – required for the correct reasoning chain                  #
###############################################################################

@_make_tool
def get_product_category_id_tool(category_name: str) -> int:
    """Return the surrogate-key identifier of a product category.

    Args:
        category_name: Human-readable name of the category (e.g. "Printing Papers").
    Returns:
        Integer ID used inside the database for that category.
    """
    return get_product_category_id(category_name)


@_make_tool
def get_region_id_tool(region_name: str) -> int:
    """Return the surrogate-key identifier of a geographical region.

    Args:
        region_name: Region label such as "North America".
    Returns:
        Integer ID used inside the database for that region.
    """
    return get_region_id(region_name)


@_make_tool
def get_global_metric_millions_tool(
    product_category_id: int,
    year: int,
    metric_name: str,
) -> float:
    """Fetch a *global* financial metric expressed in **millions** USD.

    Args:
        product_category_id: Surrogate key of the product category.
        year: Fiscal year (e.g. 2014).
        metric_name: Metric label such as "sales" (case-insensitive).
    Returns:
        The metric value in millions of U.S. dollars.
    """
    return get_global_metric_millions(product_category_id, year, metric_name)


@_make_tool
def get_regional_sales_billion_tool(
    region_id: int,
    product_category_id: int,
    year: int,
) -> float:
    """Return *regional* product sales expressed in **billions** USD.

    Args:
        region_id: Surrogate key of the geographical region.
        product_category_id: Surrogate key of the product category.
        year: Fiscal year of interest.
    Returns:
        Sales amount in billions of U.S. dollars.
    """
    return get_regional_sales_billion(region_id, product_category_id, year)


@_make_tool
def convert_billions_to_millions_tool(amount_billion: float) -> float:
    """Convert a monetary value from billions to millions of U.S. dollars.

    Args:
        amount_billion: Monetary amount expressed in billions USD.
    Returns:
        Same amount expressed in millions USD.
    """
    return convert_billions_to_millions(amount_billion)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> int:
    """Compute the rounded integer percentage of *part* relative to *whole*.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction (must be non-zero).
    Returns:
        ``round(100 * part / whole)`` as an integer.
    """
    return calculate_percentage(part, whole)

###############################################################################
# 2️⃣  Supplementary / distraction tools – not needed for the optimal answer #
###############################################################################

@_make_tool
def list_available_product_categories_tool() -> List[str]:
    """Return the list of product-category names present in the database.

    Returns:
        A list of category names sorted alphabetically.
    """
    return list_available_product_categories()


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the list of geographical regions present in the database.

    Returns:
        A list of region names sorted alphabetically.
    """
    return list_regions()


@_make_tool
def get_random_metric_value_tool(year: int) -> Tuple[str, float]:
    """Return **one random** (metric_name, value_millions) pair for a year.

    This is a *decoy* helper included only to enlarge the search space – it is
    *not* required for answering the evaluation question.

    Args:
        year: Fiscal year for which a random metric should be returned.
    Returns:
        A tuple ``(metric_name, value_millions)``.
    """
    return get_random_metric_value(year)

# ---------------------------------------------------------------------------
# Public export – list of all tools offered to the agent
# ---------------------------------------------------------------------------

TOOLS = [
    # Core tools
    get_product_category_id_tool,
    get_region_id_tool,
    get_global_metric_millions_tool,
    get_regional_sales_billion_tool,
    convert_billions_to_millions_tool,
    calculate_percentage_tool,
    # Extras (noise)
    list_available_product_categories_tool,
    list_regions_tool,
    get_random_metric_value_tool,
]
