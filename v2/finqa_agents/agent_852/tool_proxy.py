"""
tool_proxy.py
--------------
Bridge-layer that exposes the domain-specific helper functions implemented in
`tools_augmented.py` as *smolagents* compatible tools.  The only public symbol
is `TOOLS` – a list with all tool objects that the `agent_runner.py` script
expects to import and pass to `ToolCallingAgent`.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic (plain Python functions)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    fetch_category_id_by_code,
    fetch_yearly_amount,
    get_unit_multiplier,
    convert_to_millions,
    is_first_number_greater,
    list_years_for_category,
)

###############################################################################
#                          ↘  TOOL WRAPPERS  ↙                               #
###############################################################################


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return every security-category code present in the synthetic DB.

    Returns:
        List with codes such as ["AFS", "HTM", "TRD"].
    """
    return list_all_categories()


@_make_tool
def fetch_category_id_by_code_tool(code: str) -> Optional[int]:
    """Resolve a human-readable security *code* (e.g., "AFS") to its internal
    `category_id`.

    Args:
        code: Security category code (case-insensitive).

    Returns:
        Corresponding integer identifier or ``None`` if the code is unknown.
    """
    return fetch_category_id_by_code(code)


@_make_tool
def fetch_yearly_amount_tool(year: int, category_id: int) -> Optional[Tuple[int, str]]:
    """Retrieve the raw stored amount for *year* & *category_id*.

    Args:
        year: Fiscal year of interest (e.g., 2017).
        category_id: Identifier obtained via `fetch_category_id_by_code_tool`.

    Returns:
        Tuple ``(amount, unit)`` where *amount* is an int and *unit* a string
        like "USD_thousands", or ``None`` if the record is missing.
    """
    return fetch_yearly_amount(year, category_id)


@_make_tool
def get_unit_multiplier_tool(unit: str) -> Optional[int]:
    """Return the multiplier that converts *unit* to plain USD.

    Args:
        unit: Unit label stored in the DB (e.g., "USD_thousands").

    Returns:
        Integer multiplier (e.g., 1000) or ``None`` if unit is unknown.
    """
    return get_unit_multiplier(unit)


@_make_tool
def convert_to_millions_tool(amount: int, unit: str) -> float:
    """Convert a raw *amount* tagged with *unit* into **millions** of USD.

    Args:
        amount: Numeric value as stored in the DB.
        unit: Associated unit label.

    Returns:
        Amount expressed in millions of USD.
    """
    return convert_to_millions(amount, unit)


@_make_tool
def is_first_number_greater_tool(value1: float, value2: float) -> bool:
    """Boolean comparison helper.

    Args:
        value1: First numeric value.
        value2: Second numeric value.

    Returns:
        ``True`` if *value1* > *value2*, else ``False``.
    """
    return is_first_number_greater(value1, value2)


@_make_tool
def list_years_for_category_tool(code: str) -> List[int]:
    """List every fiscal year available for the given *code*.

    Args:
        code: Security category code.

    Returns:
        List of years for which data exists.
    """
    return list_years_for_category(code)


###############################################################################
# Public export – this is what `agent_runner.py` imports                     #
###############################################################################

TOOLS = [
    list_all_categories_tool,
    fetch_category_id_by_code_tool,
    fetch_yearly_amount_tool,
    get_unit_multiplier_tool,
    convert_to_millions_tool,
    is_first_number_greater_tool,
    list_years_for_category_tool,
]
