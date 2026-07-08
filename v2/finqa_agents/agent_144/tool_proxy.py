from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the augmented finance-domain helpers as *smolagents* tools so that
`agent_runner.py` can import and pass them to a `ToolCallingAgent`.
The wrappers do **not** contain any business logic – they simply forward the
calls to the real implementations in `tools_augmented.py` and provide rich
DocStrings so that the LLM receives accurate parameter / return-type schemas.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying domain helpers (actual implementations live here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_income_statement_items,
    list_tax_items,
    get_tax_item_components,
    sum_amounts,
    compute_ratio_percentage,
)

# ---------------------------------------------------------------------------
# 🛠️  TOOL WRAPPERS – these are what smolagents will expose to the LLM
# ---------------------------------------------------------------------------


@_make_tool
def list_income_statement_items_tool(  # type: ignore
    year: int,
    category: Optional[str] = None,
) -> List[Tuple[str, float]]:
    """Return income-statement items for the specified *year*.

    Args:
        year (int): Fiscal year (e.g. ``2013``).
        category (str, optional): Restrict to a category such as
            ``"nonoperating"``. If *None* (default) all categories are
            returned.

    Returns:
        list[tuple[str, float]]: Tuples of ``(item_name, amount_millions)``.
    """
    return list_income_statement_items(year, category)


@_make_tool
def list_tax_items_tool(year: int) -> List[Tuple[int, str]]:  # type: ignore
    """List every tax item recorded in the given *year*.

    Args:
        year (int): Fiscal year (e.g. ``2013``).

    Returns:
        list[tuple[int, str]]: Tuples of ``(tax_item_id, description)``.
    """
    return list_tax_items(year)


@_make_tool
def get_tax_item_components_tool(  # type: ignore
    tax_item_id: int,
    component_type: Optional[str] = None,
) -> List[Tuple[str, float]]:
    """Retrieve components (benefit / expense) for a single tax item.

    Args:
        tax_item_id (int): Identifier obtained via
            :pyfunc:`list_tax_items_tool`.
        component_type (str, optional): Filter by type – e.g. ``"benefit"``.
            When *None*, all components are returned.

    Returns:
        list[tuple[str, float]]: Tuples of ``(component_type, amount_millions)``.
    """
    return get_tax_item_components(tax_item_id, component_type)


@_make_tool
def sum_amounts_tool(numbers: List[float]) -> float:  # type: ignore
    """Return the arithmetic sum of *numbers*.

    Args:
        numbers (list[float]): Sequence like ``[48.0, 20.0]``.

    Returns:
        float: Sum of all values.
    """
    return sum_amounts(numbers)


@_make_tool
def compute_ratio_percentage_tool(numerator: float, denominator: float) -> str:  # type: ignore
    """Convert ``numerator / denominator`` into a percentage string.

    Args:
        numerator (float): Numerator value.
        denominator (float): Denominator value (must not be zero).

    Returns:
        str: Percentage formatted with one decimal place, e.g. ``"41.4%"``.
    """
    return compute_ratio_percentage(numerator, denominator)


# Slightly superfluous helper – handy for debugging / echoing intermediate text
@_make_tool
def echo_tool(text: str) -> str:  # type: ignore
    """Return *text* unchanged.  Mostly useful for debugging.

    Args:
        text (str): Any string.

    Returns:
        str: The same string passed in ``text``.
    """
    return text

# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_income_statement_items_tool,
    list_tax_items_tool,
    get_tax_item_components_tool,
    sum_amounts_tool,
    compute_ratio_percentage_tool,
    echo_tool,  # optional / distraction
]
