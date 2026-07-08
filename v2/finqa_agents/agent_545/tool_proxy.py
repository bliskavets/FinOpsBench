from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose finance-domain helper functions (declared in `tools_augmented.py`) as
*smolagents* tools so that `agent_runner.py` can import the list `TOOLS` and
wire them into a `ToolCallingAgent`.

Each wrapper’s docstring **must** provide a description for every argument so
that *smolagents* can auto-generate the JSON schema that backs the tool-calling
API.  Failure to do so triggers a `DocstringParsingException` – the very error
shown in the traceback.  We therefore follow the pattern used in the positive
example and include an "Args:" section for every parameterised function.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw helper functions from the augmented tool suite
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_valuation_methods,
    get_valuation_method_id,
    list_inventory_categories,
    get_inventory_category_id,
    get_net_inventory_amount,
    compute_percentage_change,
    get_random_inventory_amount,  # distractor
)

# ---------------------------------------------------------------------------
# Decorated wrappers – *all* parameters documented for schema generation
# ---------------------------------------------------------------------------


@_make_tool
def list_valuation_methods_tool() -> List[str]:
    """Return every inventory-valuation method present in the database.

    Args:
        None

    Returns:
        A list of valuation-method names (e.g., ["fifo", "lifo", "weighted_avg"].)
    """

    return list_valuation_methods()


@_make_tool
def get_valuation_method_id_tool(method_name: str) -> int:
    """Translate a valuation-method *name* (e.g., "fifo") to its numeric ID.

    Args:
        method_name: Human-readable valuation method, case-insensitive (e.g.,
            "fifo", "LIFO").

    Returns:
        The integer ID associated with the supplied valuation method.
    """

    return get_valuation_method_id(method_name)


@_make_tool
def list_inventory_categories_tool() -> List[str]:
    """Return the inventory categories available in the database.

    Args:
        None

    Returns:
        A list of category names (e.g., ["merchandise", "product_core"].)
    """

    return list_inventory_categories()


@_make_tool
def get_inventory_category_id_tool(category_name: str) -> int:
    """Convert an inventory-category *name* to its numeric ID.

    Args:
        category_name: Human-readable category name (e.g., "merchandise").

    Returns:
        The integer ID mapped to the given category within the database.
    """

    return get_inventory_category_id(category_name)


@_make_tool
def get_net_inventory_amount_tool(year: int, valuation_method_id: int, category_id: int) -> int:
    """Return the *net* inventory balance for the given dimensions.

    Args:
        year: Fiscal year of interest (e.g., 2013).
        valuation_method_id: Numeric ID obtained from
            `get_valuation_method_id_tool`.
        category_id: Numeric ID obtained from `get_inventory_category_id_tool`.

    Returns:
        The net inventory amount in raw US dollars.
    """

    return get_net_inventory_amount(year, valuation_method_id, category_id)


@_make_tool
def compute_percentage_change_tool(original_value: float, new_value: float) -> float:
    """Compute the percentage change from *original_value* to *new_value*.

    Args:
        original_value: Starting numeric amount.
        new_value: Ending numeric amount.

    Returns:
        Percentage change expressed as a float (positive for increase,
        negative for decrease).
    """

    return compute_percentage_change(original_value, new_value)


# ---------------------------------------------------------------------------
# Distractor – not required for the optimal reasoning chain
# ---------------------------------------------------------------------------

@_make_tool
def get_random_inventory_amount_tool(year: int) -> int:
    """Return a random net inventory balance for the specified year.

    This helper is intentionally *not* required to solve the task; it merely
    enlarges the action space so that strong planning is rewarded.

    Args:
        year: Fiscal year for which to fetch a random net inventory amount.

    Returns:
        A randomly selected net inventory amount (int).
    """

    return get_random_inventory_amount(year)


# ---------------------------------------------------------------------------
# Aggregate list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_valuation_methods_tool,
    get_valuation_method_id_tool,
    list_inventory_categories_tool,
    get_inventory_category_id_tool,
    get_net_inventory_amount_tool,
    compute_percentage_change_tool,
    # distractor placed at the end
    get_random_inventory_amount_tool,
]
