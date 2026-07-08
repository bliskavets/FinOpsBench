from __future__ import annotations

"""tool_proxy.py

This module adapts the *raw* helper functions defined in ``tools_augmented.py``
into *smolagents*-compatible tools.  Each wrapper is decorated with the
``@tool`` decorator (re-exported here as ``_make_tool``) so that the
``ToolCallingAgent`` used in *agent_runner.py* can discover argument/return-
value schemas automatically.

The public constant ``TOOLS`` is a list containing **all** wrapped tools that
ship with the synthetic finance environment.  The order is not important but
is kept roughly thematic (discovery ➔ lookup ➔ computation) for readability.
"""

from typing import Dict, List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *raw* helper functions we want to expose as tools
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    get_category_id,
    get_year_id,
    list_accounting_methods,
    get_method_id,
    get_total_balance_million,
    get_balance_component,
    list_balance_components,
    convert_million_to_billion,
    convert_unit,
    round_up_to_tenth,
)

# ---------------------------------------------------------------------------
# Wrapper layer – annotate every argument so smolagents can infer schemas
# ---------------------------------------------------------------------------


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return a list of all category names stored in the database.

    Returns:
        List[str]: Sorted list of financing-category labels.
    """

    return list_all_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a *category* name to its surrogate key (integer id).

    Args:
        category_name (str): Exact category label stored in the DB.

    Returns:
        int: Internal ID used in the ``categories`` dimension table.
    """

    return get_category_id(category_name)


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a calendar year (e.g. 2010) to the DB dimension id.

    Args:
        year (int): Calendar year.

    Returns:
        int: Internal ID from the ``years`` table.
    """

    return get_year_id(year)


@_make_tool
def list_accounting_methods_tool() -> Dict[str, str]:
    """Return available accounting-method codes with descriptions.

    Returns:
        Dict[str, str]: Mapping such as ``{"FV": "Fair value option", ...}``.
    """

    return list_accounting_methods()


@_make_tool
def get_method_id_tool(method_code: str) -> int:
    """Translate an accounting-method *code* (e.g. "FV") into its id.

    Args:
        method_code (str): Short code representing an accounting method.

    Returns:
        int: Dimension-table surrogate key.
    """

    return get_method_id(method_code)


@_make_tool
def get_total_balance_million_tool(year: int, category_name: str) -> float:
    """Return the total year-end balance (unit: million USD).

    Args:
        year (int): Calendar year.
        category_name (str): Financing-category label.

    Returns:
        float: Amount expressed in *millions* of USD.
    """

    return get_total_balance_million(year, category_name)


@_make_tool
def get_balance_component_tool(year: int, category_name: str, method_code: str) -> Tuple[float, str]:
    """Return the (amount, unit) for a specific accounting slice.

    Args:
        year (int): Calendar year.
        category_name (str): Financing-category label.
        method_code (str): Accounting-method code (e.g. "FV").

    Returns:
        Tuple[float, str]: ``(amount, unit)`` where *unit* is "million" or "billion".
    """

    return get_balance_component(year, category_name, method_code)


@_make_tool
def list_balance_components_tool(year: int, category_name: str) -> List[Tuple[str, float, str]]:
    """Return all accounting slices for a given year & category.

    Args:
        year (int): Calendar year.
        category_name (str): Financing-category label.

    Returns:
        List[Tuple[str, float, str]]: ``[(method_code, amount, unit), ...]``.
    """

    return list_balance_components(year, category_name)


@_make_tool
def convert_million_to_billion_tool(amount_million: float) -> float:
    """Convert a monetary amount from millions ➔ billions.

    Args:
        amount_million (float): Value in millions of USD.

    Returns:
        float: Same value in billions of USD.
    """

    return convert_million_to_billion(amount_million)


@_make_tool
def convert_unit_tool(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert between the units "million" and "billion".

    Args:
        amount (float): Numeric value.
        from_unit (str): Current unit ("million" or "billion").
        to_unit (str): Desired unit ("million" or "billion").

    Returns:
        float: Amount expressed in *to_unit*.
    """

    return convert_unit(amount, from_unit, to_unit)


@_make_tool
def round_up_to_tenth_tool(amount_billion: float) -> float:
    """Round *up* to the next 0.1 billion.

    Args:
        amount_billion (float): Amount in billions.

    Returns:
        float: Value rounded **upwards** to one decimal place.
    """

    return round_up_to_tenth(amount_billion)


# ---------------------------------------------------------------------------
# Public registry used by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    # Discovery helpers
    list_all_categories_tool,
    list_accounting_methods_tool,
    # Dimension look-ups
    get_category_id_tool,
    get_year_id_tool,
    get_method_id_tool,
    # Balance retrieval / inspection
    get_total_balance_million_tool,
    get_balance_component_tool,
    list_balance_components_tool,
    # Unit conversion & rounding
    convert_million_to_billion_tool,
    convert_unit_tool,
    round_up_to_tenth_tool,
]