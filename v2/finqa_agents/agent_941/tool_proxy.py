from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in *tools_augmented.py* as smolagents
callable tools.  Each wrapper must contain a fully-specified docstring so
that smolagents can derive an OpenAI-compatible JSON schema.  The wrappers
are collected in the public ``TOOLS`` list, which *agent_runner.py* imports.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_products_by_category,
    find_product_ids_by_keyword,
    get_measurement_unit_for_product,
    get_yearly_volume,
    compute_difference,
    extract_fractional_component,
    get_random_yearly_volume,  # distraction / diagnostic
)

###############################################################################
# smolagents-compatible wrappers
###############################################################################


@_make_tool
def list_products_by_category_tool(category: str) -> List[Tuple[int, str]]:
    """Return products that belong to the specified business *category*.

    Args:
        category: Business category filter (case-insensitive), e.g. "Packaging".

    Returns:
        A list of ``(product_id, product_name)`` tuples for all matching
        products.  The list is empty when no products fall under the supplied
        category.
    """
    return list_products_by_category(category)


@_make_tool
def find_product_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Locate product IDs whose name contains *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search for within product names.

    Returns:
        A list of matching ``product_id`` integers.  An empty list is returned
        if no products satisfy the search criterion.
    """
    return find_product_ids_by_keyword(keyword)


@_make_tool
def get_measurement_unit_for_product_tool(product_id: int) -> Optional[str]:
    """Return the textual measurement unit for *product_id*.

    Args:
        product_id: Identifier of the product whose unit is requested.

    Returns:
        The unit name (e.g. "billion square feet") or ``None`` when the
        database contains no volume records for the product.
    """
    return get_measurement_unit_for_product(product_id)


@_make_tool
def get_yearly_volume_tool(product_id: int, year: int) -> Optional[float]:
    """Return the reported volume for a given product and fiscal year.

    Args:
        product_id: Identifier of the product.
        year: Four-digit fiscal year (e.g. 2004).

    Returns:
        The volume value as a ``float`` or ``None`` if the (product, year)
        combination is absent from the data set.
    """
    return get_yearly_volume(product_id, year)


@_make_tool
def compute_difference_tool(value_a: float, value_b: float, decimal_places: int = 2) -> float:
    """Compute ``|value_a − value_b|`` rounded to *decimal_places* places.

    Args:
        value_a: First numeric value.
        value_b: Second numeric value.
        decimal_places: Number of digits to keep after the decimal point
            (default = 2).

    Returns:
        The absolute difference between *value_a* and *value_b*, rounded to the
        requested precision.
    """
    return compute_difference(value_a, value_b, decimal_places=decimal_places)


@_make_tool
def extract_fractional_component_tool(number: float, decimal_places: int = 1) -> float:
    """Extract only the fractional part of *number*.

    Args:
        number: Numeric value, e.g. ``1.8``.
        decimal_places: Precision for the returned fractional component
            (default = 1).

    Returns:
        The fractional component (e.g. ``0.8``) rounded to the specified
        precision.
    """
    return extract_fractional_component(number, decimal_places=decimal_places)


@_make_tool
def get_random_yearly_volume_tool(product_id: int) -> Optional[float]:
    """Return a randomly selected yearly volume for the specified product.

    Args:
        product_id: Identifier of the product from which to sample a random
            volume record.

    Returns:
        A randomly chosen volume value as a ``float`` if the product has at
        least one historical record; otherwise ``None``.
    """
    return get_random_yearly_volume(product_id)


###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_products_by_category_tool,
    find_product_ids_by_keyword_tool,
    get_measurement_unit_for_product_tool,
    get_yearly_volume_tool,
    compute_difference_tool,
    extract_fractional_component_tool,
    get_random_yearly_volume_tool,  # distraction – still exposed
]
