from __future__ import annotations

"""tool_proxy.py
─────────────────
Expose the domain-specific helpers from *tools_augmented.py* as *smolagents*
Tool objects so they can be invoked by the generic `agent_runner.py` script.

Every helper is wrapped with the `@_make_tool` decorator and then gathered
into the `TOOLS` list that `agent_runner` imports.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    compute_adjusted_ending_balance,
    get_amount_by_year_and_code,
    get_amount_by_year_and_id,
    get_line_item_description,
    get_line_item_id,
    list_available_line_item_codes,
)

###############################################################################
# 1️⃣  Wrap each domain helper in a smolagents.Tool
###############################################################################

@_make_tool
def compute_adjusted_ending_balance_tool(year: int = 2013) -> int:  # noqa: D401
    """Return the mortgage repurchase liability ending balance *excluding* the
    reclassification to litigation reserve for the supplied fiscal *year*.

    Args:
        year: Fiscal year for which the adjusted ending balance is requested.
            Defaults to **2013**.
    Returns:
        The adjusted ending balance expressed in millions of USD.
    """
    return compute_adjusted_ending_balance(year)


@_make_tool
def get_amount_by_year_and_code_tool(year: int, code: str) -> int:
    """Fetch the amount (in millions) for a given public line-item *code*.

    Args:
        year: Fiscal year being queried (e.g. ``2013``).
        code: Public line-item code such as ``"RL_END"``.
    Returns:
        Signed integer amount stored for that (year, code) pair.
    """
    return get_amount_by_year_and_code(year, code)


@_make_tool
def get_amount_by_year_and_id_tool(year: int, line_item_id: int) -> int:
    """Fetch the amount (in millions) for a given internal *line_item_id*.

    Args:
        year: Fiscal year being queried (e.g. ``2013``).
        line_item_id: Primary-key value from the ``line_items`` table.
    Returns:
        Signed integer amount stored for that (year, id) pair.
    """
    return get_amount_by_year_and_id(year, line_item_id)


@_make_tool
def get_line_item_description_tool(code: str) -> str:
    """Return the human-readable description for a line-item *code*.

    Args:
        code: Public line-item code (e.g. ``"RL_RECLASS"``).
    Returns:
        Descriptive label associated with the supplied code.
    """
    return get_line_item_description(code)


@_make_tool
def get_line_item_id_tool(code: str) -> int:
    """Resolve a public line-item *code* to its internal numeric identifier.

    Args:
        code: Public line-item code (e.g. ``"RL_END"``).
    Returns:
        Integer primary-key value in the ``line_items`` table.
    """
    return get_line_item_id(code)


@_make_tool
def list_available_line_item_codes_tool() -> List[str]:
    """List every line-item code present in the database.

    Returns:
        Alphabetically-sorted list of available line-item codes.
    """
    return list_available_line_item_codes()

###############################################################################
# 2️⃣  Collect the wrapped Tool objects in the exact order expected.
###############################################################################

TOOLS = [
    compute_adjusted_ending_balance_tool,
    get_amount_by_year_and_code_tool,
    get_amount_by_year_and_id_tool,
    get_line_item_description_tool,
    get_line_item_id_tool,
    list_available_line_item_codes_tool,
]
