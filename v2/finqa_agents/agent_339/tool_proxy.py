from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions from *tools_augmented.py* to a
HuggingFace *smolagents* `ToolCallingAgent`.  Each helper is wrapped with the
`@smolagents.tools.tool` decorator so that the agent can discover, validate and
invoke the function via the normal JSON-based tool-calling mechanism.

The public contract required by *agent_runner.py* is the module-level variable
``TOOLS`` – a list containing every wrapped tool object.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Import the low-level helpers that actually talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_for_sale_security_categories,
    list_all_security_categories,
    is_category_available_for_sale,
    get_lot_codes_for_category,
    get_lot_acquisition_cost,
    get_lot_latest_fair_value,
    get_average_fair_value_for_category,
)

# ---------------------------------------------------------------------------
#  Thin wrapper functions – **only** purpose is to attach JSON schema & name
# ---------------------------------------------------------------------------


@_make_tool
def list_available_for_sale_security_categories_tool() -> List[str]:
    """Return all security-category names that are *available-for-sale* (AFS).

    Returns:
        List[str]: Sorted list of AFS security-category names.
    """

    return list_available_for_sale_security_categories()


@_make_tool
def list_all_security_categories_tool() -> List[str]:
    """Return the names of *every* security category in the database.

    Returns:
        List[str]: Sorted list with every security-category name, regardless
        of accounting classification.
    """

    return list_all_security_categories()


@_make_tool
def is_category_available_for_sale_tool(category_name: str) -> bool:  # noqa: D401
    """Indicate whether ``category_name`` is classified as available-for-sale.

    Args:
        category_name: Exact security-category name to inspect.

    Returns:
        bool: ``True`` if the category is AFS, otherwise ``False``.
    """

    return is_category_available_for_sale(category_name)


@_make_tool
def get_lot_codes_for_category_tool(category_name: str) -> List[str]:
    """Return the lot codes that belong to a given security category.

    Args:
        category_name: Security-category name whose lots will be listed.

    Returns:
        List[str]: List of lot-code strings.
    """

    return get_lot_codes_for_category(category_name)


@_make_tool
def get_lot_acquisition_cost_tool(lot_code: str) -> float:
    """Return the historical acquisition *cost* (in millions USD) for a lot.

    Args:
        lot_code: Identifier of the lot.

    Returns:
        float: Acquisition cost in *millions* of USD.
    """

    return get_lot_acquisition_cost(lot_code)


@_make_tool
def get_lot_latest_fair_value_tool(lot_code: str) -> float:
    """Return the most recent *fair value* (in millions USD) recorded for a lot.

    Args:
        lot_code: Identifier of the lot.

    Returns:
        float: Latest fair value in *millions* of USD.
    """

    return get_lot_latest_fair_value(lot_code)


@_make_tool
def get_average_fair_value_for_category_tool(category_name: str) -> float:
    """Return the average of the latest fair values across all lots in a category.

    This helper is *supplementary* – it is **not** required for the optimal
    reasoning path but may aid exploration.

    Args:
        category_name: Security-category name.

    Returns:
        float: Average latest fair value (*millions* USD).  If the category has
        no lots, ``0.0`` is returned.
    """

    return get_average_fair_value_for_category(category_name) or 0.0


# ---------------------------------------------------------------------------
# Public export consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_for_sale_security_categories_tool,
    list_all_security_categories_tool,
    is_category_available_for_sale_tool,
    get_lot_codes_for_category_tool,
    get_lot_acquisition_cost_tool,
    get_lot_latest_fair_value_tool,
    get_average_fair_value_for_category_tool,
]
