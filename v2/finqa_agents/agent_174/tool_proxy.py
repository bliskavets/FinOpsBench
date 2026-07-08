from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in *tools_augmented.py* as `smolagents`
compatible tools so that `agent_runner.py` can import and use them.

The only public symbol relied upon by *agent_runner.py* is ``TOOLS`` – a list
containing each wrapped Tool object.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_category_code,
    list_committed_amounts,
    list_expected_amounts,
    get_total_obligations,
    sum_amounts,
    calculate_percentage,
)

###############################################################################
# 🔧  Wrap each helper with @_make_tool so the LLM can call them dynamically
###############################################################################


@_make_tool
def get_category_code_tool(category_name: str) -> str:
    """Return the internal three-letter code for a contractual-obligation category.

    Args:
        category_name (str): Canonical name such as ``"purchase_obligations"``.

    Returns:
        str: The category code, e.g. ``"PUR"``.
    """

    return get_category_code(category_name)


@_make_tool
def list_committed_amounts_tool(
    category_code: str, fiscal_year: int
) -> List[Tuple[str, float]]:
    """List all *committed* sub-category amounts for a given category & year.

    Args:
        category_code (str): Three-letter internal code (e.g. ``"PUR"``).
        fiscal_year (int): Fiscal year to query, e.g. ``2010``.

    Returns:
        List[Tuple[str, float]]: ``(subcategory, amount_mm)`` tuples. Amounts
        are expressed in millions of USD.
    """

    return list_committed_amounts(category_code, fiscal_year)


@_make_tool
def list_expected_amounts_tool(
    category_code: str, fiscal_year: int
) -> List[Tuple[str, float]]:
    """List *expected* (non-committed) obligation amounts – mainly a distractor.

    Args:
        category_code (str): Three-letter internal code.
        fiscal_year (int): Fiscal year to query.

    Returns:
        List[Tuple[str, float]]: ``(subcategory, amount_mm)`` tuples in
        millions of USD.
    """

    return list_expected_amounts(category_code, fiscal_year)


@_make_tool
def get_total_obligations_tool(fiscal_year: int) -> float:
    """Return the company-wide aggregate contractual obligations for a year.

    Args:
        fiscal_year (int): Year to query, e.g. ``2010``.

    Returns:
        float: Total obligations in millions of USD.
    """

    return get_total_obligations(fiscal_year)


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Return the arithmetic sum of the provided numeric values.

    Args:
        amounts (List[float]): A list of numeric values (ints or floats).

    Returns:
        float: The sum of all elements in ``amounts``.
    """

    # Make sure everything is a float before summing to avoid type issues.
    return sum_amounts([float(x) for x in amounts])


@_make_tool
def calculate_percentage_tool(
    numerator: float, denominator: float, round_to: int = 0
) -> float:
    """Compute ``(numerator / denominator) × 100`` and round as specified.

    Args:
        numerator (float): Numerator value.
        denominator (float): Denominator value (must be non-zero).
        round_to (int, optional): Decimal places to round to (default ``0`` –
            whole-number rounding).

    Returns:
        float: The resulting percentage after rounding.
    """

    return calculate_percentage(float(numerator), float(denominator), int(round_to))

###############################################################################
# 📦  Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    get_category_code_tool,
    list_committed_amounts_tool,
    list_expected_amounts_tool,  # included even though it is mainly a distractor
    get_total_obligations_tool,
    sum_amounts_tool,
    calculate_percentage_tool,
]
