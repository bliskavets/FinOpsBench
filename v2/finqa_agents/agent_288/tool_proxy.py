from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the *exact* set of tools that are available in **tools_augmented.py**
so that `agent_runner.py` (or any other client that relies on HuggingFace’s
*smolagents* `ToolCallingAgent`) can import and use them via the global
`TOOLS` list.

Each primitive function in *tools_augmented.py* is wrapped with
`@smolagents.tools.tool` so that the library can automatically derive the JSON
schema necessary for function-calling.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level primitives coming from our augmented synthetic DB wrapper
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    list_items_in_category,
    search_financial_item,
    get_item_amount,
    compute_percentage,
    sum_category_amount,  # included as a (distractor) utility – still exposed
)

###############################################################################
# 1.  Wrap the primitives so *smolagents* can build a JSON schema for each
#     tool.  **The tools do nothing more than forward the call** to the
#     underlying helper in *tools_augmented.py*.
###############################################################################

@_make_tool
def list_categories_tool() -> List[str]:
    """Return every top-level financial category stored in the DB.

    Returns:
        List[str]: Alphabetically-sorted category names.
    """
    return list_categories()


@_make_tool
def list_items_in_category_tool(category_name: str) -> List[str]:
    """List canonical item names that belong to *category_name* (case-insensitive).

    Args:
        category_name: Category to inspect.

    Returns:
        List[str]: Sorted canonical item names.
    """
    return list_items_in_category(category_name)


@_make_tool
def search_financial_item_tool(keyword: str) -> List[str]:
    """Keyword search across canonical names *and* aliases.

    Args:
        keyword: Term to search (case-insensitive).

    Returns:
        List[str]: Matching canonical item names sorted alphabetically.
    """
    return search_financial_item(keyword)


@_make_tool
def get_item_amount_tool(item_name: str) -> float:
    """Return the monetary amount (in millions USD) for *item_name*.

    Args:
        item_name: Exact canonical item name (case-sensitive).

    Returns:
        float: Amount in millions of USD.
    """
    return get_item_amount(item_name)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute *numerator / denominator* as a percentage string.

    Args:
        numerator: Numerator value.
        denominator: Denominator value (non-zero).
        decimals: Number of decimal places (default 1).

    Returns:
        str: Formatted percentage (e.g., "6.2%").
    """
    return compute_percentage(numerator, denominator, decimals)


@_make_tool
def sum_category_amount_tool(category_name: str) -> float:
    """Sum all item amounts within *category_name* (in millions USD).

    Args:
        category_name: Category whose items will be aggregated.

    Returns:
        float: Total amount in millions USD.
    """
    return sum_category_amount(category_name)


###############################################################################
# 2.  Public list consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    list_categories_tool,
    list_items_in_category_tool,
    search_financial_item_tool,
    get_item_amount_tool,
    compute_percentage_tool,
    sum_category_amount_tool,  # noise but harmless
]
