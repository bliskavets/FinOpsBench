from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Public bridge module that exposes the *domain* helpers from ``tools_augmented``
through the HuggingFace *smolagents* tool interface.  The list called
``TOOLS`` is imported by ``agent_runner.py`` and therefore **must** contain
only objects produced by the ``@tool`` decorator shipped with *smolagents*.

Every wrapper function below adds a clear, parameter-level docstring so the
smolagents schema builder can infer types without errors.
"""

from typing import Dict, List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    calculate_percentage,
    get_capital_item,
    get_debt_components,
    get_liquidity_items,
    sum_amounts,
)

###############################################################################
# Individual tool wrappers
###############################################################################


@_make_tool
def get_debt_components_tool(fiscal_year: int) -> Dict[str, float]:
    """Return the *debt* line-items for the given fiscal year.

    Args:
        fiscal_year: 4-digit fiscal year (e.g. ``2006``).

    Returns:
        Mapping whose keys are item names (e.g. ``"notes_payable"``) and whose
        values are the corresponding amounts expressed in *millions* of U.S.
        dollars.
    """

    return get_debt_components(fiscal_year)


@_make_tool
def get_capital_item_tool(fiscal_year: int, item_name: str) -> float:
    """Return a *capital-structure* figure for the specified fiscal year.

    Args:
        fiscal_year: Fiscal year of interest (e.g. ``2006``).
        item_name:   Name of the capital metric, for example ``"total_debt"``
                     or ``"total_capital"``.

    Returns:
        Requested amount in **millions** of U.S. dollars.
    """

    return get_capital_item(fiscal_year, item_name)


@_make_tool
def get_liquidity_items_tool(fiscal_year: int) -> Dict[str, float]:
    """Return cash & near-cash positions for the given fiscal year.

    Args:
        fiscal_year: 4-digit fiscal year (e.g. ``2006``).

    Returns:
        Dictionary mapping liquidity item names to their amounts (millions of
        USD).
    """

    return get_liquidity_items(fiscal_year)


@_make_tool
def sum_amounts_list_tool(amounts: List[float]) -> float:
    """Return the arithmetic sum of a *list* of numeric values.

    Args:
        amounts: List of amounts, each expressed in millions of USD.

    Returns:
        Sum of the supplied numbers (millions of USD).
    """

    return sum_amounts(amounts)


@_make_tool
def sum_amounts_dict_tool(amount_mapping: Dict[str, float]) -> float:
    """Return the arithmetic sum of the **values** in the supplied mapping.

    Args:
        amount_mapping: Mapping whose values are numeric amounts (millions of
            USD).  The keys are ignored for the summation purpose.

    Returns:
        Sum of the mapping values (millions of USD).
    """

    return sum_amounts(amount_mapping)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:
    """Compute ``(part / whole) × 100`` and round to *decimals* places.

    Args:
        part:     Numerator of the percentage calculation.
        whole:    Denominator of the percentage calculation.
        decimals: Number of decimal places to round to (default **1**).

    Returns:
        Percentage value rounded to the requested precision.
    """

    return calculate_percentage(part, whole, decimals)

###############################################################################
# Aggregate all tool objects expected by ``agent_runner.py``
###############################################################################

TOOLS = [
    get_debt_components_tool,
    get_capital_item_tool,
    get_liquidity_items_tool,
    sum_amounts_list_tool,
    sum_amounts_dict_tool,
    calculate_percentage_tool,
]
