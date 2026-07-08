from __future__ import annotations

"""tool_proxy.py – bridges *tools_augmented.py* into smolagents-compatible
wrapper functions.

Each public helper we want the LLM to be able to call is wrapped with
`@_make_tool` so that *smolagents* can expose it as an actionable tool.  Every
wrapper contains a Google-style docstring with explicit per-argument
descriptions – a requirement enforced by `smolagents.tools`.

The set of wrapped tools matches exactly the functions the agent may need to
solve the task, plus a few distractors to mirror the richer environment.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw implementations from the domain-specific toolbox
# ---------------------------------------------------------------------------
import tools_augmented as t

###############################################################################
# Core tools – required for the optimal reasoning chain
###############################################################################

@_make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Return the internal *year_id* for a calendar year.

    Args:
        calendar_year: Four-digit calendar year such as ``2014``.

    Returns:
        Integer primary-key ``year_id`` used in table ``dim_year``.
    """
    return t.get_year_id(calendar_year)


@_make_tool
def get_reserve_type_id_tool(category: str) -> int:
    """Return the internal identifier for a reserve category.

    Args:
        category: Reserve category name (e.g., ``"specific"``).  Case-insensitive.

    Returns:
        Integer ``reserve_type_id`` from ``dim_reserve_type``.
    """
    return t.get_reserve_type_id(category)


@_make_tool
def get_reserve_amount_million_tool(year_id: int, reserve_type_id: int) -> float:
    """Fetch the reserve amount expressed in *millions* of USD.

    Args:
        year_id: Identifier from ``dim_year``.
        reserve_type_id: Identifier from ``dim_reserve_type``.

    Returns:
        Reserve amount in millions of U.S. dollars.
    """
    return t.get_reserve_amount_million(year_id, reserve_type_id)


@_make_tool
def million_to_billion_tool(amount_million: float) -> float:
    """Convert an amount stated in millions into billions.

    Args:
        amount_million: Numeric amount in millions.

    Returns:
        Equivalent amount in billions.
    """
    return t.million_to_billion(amount_million)


@_make_tool
def add_numbers_tool(a: float, b: float) -> float:
    """Return the arithmetic sum of *a* and *b*.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        ``a + b`` as a float.
    """
    return t.add_numbers(a, b)


@_make_tool
def format_billion_number_tool(number: float) -> str:
    """Format a billions figure so sub-unitary values drop the leading zero.

    Args:
        number: Numeric value expressed in billions.

    Returns:
        Formatted string (e.g., ``".9"`` instead of ``"0.9"``).
    """
    return t.format_billion_number(number)

###############################################################################
# Supplementary / noise tools – not necessary for the correct answer but
# included to mirror the full toolbox and offer distractions.
###############################################################################

@_make_tool
def list_all_years_tool() -> List[int]:
    """Return every calendar year present in the database (noise tool).

    Args:
        None

    Returns:
        List of calendar years sorted ascending.
    """
    return t.list_all_years()


@_make_tool
def list_reserve_categories_tool() -> List[str]:
    """Return all reserve categories available in the DB (noise tool).

    Args:
        None

    Returns:
        List of category strings.
    """
    return t.list_reserve_categories()


@_make_tool
def get_general_reserve_amount_billion_tool(calendar_year: int) -> float:
    """Return *general* reserve amount for a given year (distractor).

    Args:
        calendar_year: Four-digit calendar year.

    Returns:
        General reserve amount expressed in billions of USD.
    """
    return t.get_general_reserve_amount_billion(calendar_year)


@_make_tool
def list_unit_conversion_factors_tool() -> List[Tuple[str, float]]:
    """Return the unit-conversion factors table (noise tool).

    Args:
        None

    Returns:
        List of ``(unit, factor_to_billion)`` tuples.
    """
    return t.list_unit_conversion_factors()

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    # Core
    get_year_id_tool,
    get_reserve_type_id_tool,
    get_reserve_amount_million_tool,
    million_to_billion_tool,
    add_numbers_tool,
    format_billion_number_tool,
    # Noise / supplementary
    list_all_years_tool,
    list_reserve_categories_tool,
    get_general_reserve_amount_billion_tool,
    list_unit_conversion_factors_tool,
]