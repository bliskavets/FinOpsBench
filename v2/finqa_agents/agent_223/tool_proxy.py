from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin wrapper that exposes the domain-specific helper functions defined in
``tools_augmented.py`` as *smolagents* compatible tools.  The agent_runner.py
script simply imports the ``TOOLS`` list from this module and passes it to the
``ToolCallingAgent`` constructor.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic functions (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_factor_amount,
    get_factor_category,
    list_factors_with_decrease,
    sum_numbers,
)

# ---------------------------------------------------------------------------
# Tool wrappers – the docstrings double as the JSON schema for smolagents.
# ---------------------------------------------------------------------------


@_make_tool
def list_factors_with_decrease_tool(period: str) -> List[Dict[str, Any]]:  # noqa: E501
    """Return the revenue factors that exhibit a *decrease* during *period*.

    Args:
        period: Accounting period label (e.g. "2010-2011").

    Returns:
        A list of dictionaries with keys:
            * ``id`` – unique factor identifier (int)
            * ``factor_name`` – human-readable name (str)
            * ``category_name`` – category the factor belongs to (str)
    """

    return list_factors_with_decrease(period)


@_make_tool
def get_factor_amount_tool(
    factor_id: int,
    period: str,
    direction: str = "decrease",
) -> Optional[float]:  # noqa: E501
    """Fetch the disclosed monetary amount (in millions of USD) for a factor.

    Args:
        factor_id: Identifier obtained from ``list_factors_with_decrease_tool``.
        period: Accounting period label (e.g. "2010-2011").
        direction: Either "increase" or "decrease" (default "decrease").

    Returns:
        The amount in millions of USD, or ``None`` if not disclosed.
    """

    return get_factor_amount(factor_id, period, direction)


@_make_tool
def get_factor_category_tool(factor_id: int) -> Optional[str]:
    """Return the category name (e.g. "Fuel Costs") for the given *factor_id*.

    Args:
        factor_id: Unique identifier of the factor.

    Returns:
        Category name or ``None`` if the factor does not exist.
    """

    return get_factor_category(factor_id)


@_make_tool
def sum_numbers_tool(values: List[Optional[float]]) -> float:
    """Sum the provided numbers while skipping ``None`` entries.

    Args:
        values: A list of numbers (millions of USD). ``None`` values are ignored.

    Returns:
        The total of all non-``None`` inputs.
    """

    return sum_numbers(values)


# ---------------------------------------------------------------------------
# Public export – the list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_factors_with_decrease_tool,
    get_factor_amount_tool,
    get_factor_category_tool,
    sum_numbers_tool,
]