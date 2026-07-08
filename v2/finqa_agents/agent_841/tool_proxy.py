from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Exports a list called ``TOOLS`` that contains *smolagents*-compatible Tool
objects giving LLMs access to the domain-helper functions implemented in
``tools_augmented.py``.

The only purpose of this file is to wrap the helper functions with the
``@smolagents.tools.tool`` decorator so that `agent_runner.py` can simply do
``from tool_proxy import TOOLS`` and obtain an importable registry.

Each wrapper contains a docstring in **Google-style** with explicit *Args* and
*Returns* sections; this is required so that *smolagents* can auto-generate
JSON schemas for the tools at import time.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_instruments,
    get_year_end_balance,
    convert_amount,
    compute_percentage_change,
)

###############################################################################
# ─────────────────────────── smolagents tool wrappers ────────────────────────
###############################################################################


@_make_tool
def search_instruments_tool(keyword: str) -> List[str]:
    """Search for instruments whose name contains *keyword*.

    Args:
        keyword: Case-insensitive substring that will be matched against the
            *instrument.name* column (e.g. ``"commercial paper"``).

    Returns:
        A list of matching instrument names sorted alphabetically.
    """

    return search_instruments(keyword)


@_make_tool
def get_year_end_balance_tool(instrument_name: str, year: int) -> Dict[str, Any]:
    """Return the 31-December balance for a given instrument and year.

    Args:
        instrument_name: Exact name of the instrument (for example,
            ``"Commercial Paper"``).
        year: Four-digit calendar year (e.g. ``2008``).

    Returns:
        A dictionary with two keys:
            * ``amount`` – *float* numeric value.
            * ``unit``   – *str* of either ``"million"`` or ``"billion"``.
    """

    amount, unit = get_year_end_balance(instrument_name, year)
    return {"amount": amount, "unit": unit}


@_make_tool
def convert_amount_tool(amount: float, unit: str, to_unit: str = "billion") -> float:
    """Convert an *amount* from one unit to another (million ↔ billion).

    Args:
        amount: Numeric value to be converted.
        unit: Unit in which *amount* is currently expressed – either
            ``"million"`` or ``"billion"``.
        to_unit: Desired output unit. Defaults to ``"billion"``.

    Returns:
        The converted value expressed in *to_unit*.
    """

    return convert_amount(amount, unit, to_unit)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        new_value: The more recent or later numeric value.
        old_value: The baseline or earlier numeric value.

    Returns:
        Percentage change expressed as a float (not rounded).
    """

    return compute_percentage_change(new_value, old_value)

###############################################################################
# ────────────────────────────── Registry export ─────────────────────────────
###############################################################################

TOOLS = [
    search_instruments_tool,
    get_year_end_balance_tool,
    convert_amount_tool,
    compute_percentage_change_tool,
]