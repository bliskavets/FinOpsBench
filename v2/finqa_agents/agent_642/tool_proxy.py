from __future__ import annotations

"""tool_proxy.py
This module exposes a *TOOLS* list containing smolagents-compatible wrappers
around every raw helper found in *tools_augmented.py*.  The `agent_runner.py`
script imports this list to equip the LLM agent with the available
functionality.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw Python helpers – the actual business logic lives here
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_note_ids_by_type,
    list_years_with_expense,
    get_interest_expense,
    add_values,
    # supplementary / distractors
    list_all_note_types,
    get_note_name,
    get_libor_rate,
    convert_currency,
)

# ---------------------------------------------------------------------------
# Wrap every raw helper with the @_make_tool decorator so that smolagents can
# auto-generate JSON schemas and call them from the chat-model.
# ---------------------------------------------------------------------------


@_make_tool
def list_note_ids_by_type_tool(note_type: str) -> List[int]:
    """Return database IDs of notes whose *note_type* equals **note_type**.

    Args:
        note_type: Exact string stored in the ``note_type`` column
            (e.g. "long-term subordinated").

    Returns:
        A list of integer ``note_id`` values sorted in ascending order.
    """

    return list_note_ids_by_type(note_type)


@_make_tool
def list_years_with_expense_tool(note_id: int) -> List[int]:
    """List every fiscal year for which *note_id* has an interest-expense entry.

    Args:
        note_id: Primary-key identifier of the note in question.

    Returns:
        Sorted list of fiscal-year integers.
    """

    return list_years_with_expense(note_id)


@_make_tool
def get_interest_expense_tool(note_id: int, year: int) -> int:
    """Fetch the interest expense (thousands USD) for *note_id* in *year*.

    Args:
        note_id: Primary-key ID of the note.
        year: Fiscal year (e.g. 2016).

    Returns:
        Interest expense expressed in **thousands of US dollars**.
    """

    return get_interest_expense(note_id, year)


@_make_tool
def add_values_tool(values: List[int]) -> int:
    """Return the arithmetic sum of *values*.

    Args:
        values: List of integers to be added together.

    Returns:
        The numeric sum of all supplied integers.
    """

    return add_values(values)


# ───────────────────────────── Supplementary / decoy tools ──────────────────


@_make_tool
def list_all_note_types_tool() -> List[str]:
    """Return every distinct ``note_type`` found in the database.

    Returns:
        List of unique note-type strings (e.g. ["long-term subordinated", "senior"]).
    """

    return list_all_note_types()


@_make_tool
def get_note_name_tool(note_id: int) -> str:
    """Return the human-readable ``note_name`` for *note_id*.

    Args:
        note_id: Primary-key identifier of the note.

    Returns:
        The descriptive ``note_name`` string (e.g. "LTSN-2007").
    """

    return get_note_name(note_id)


@_make_tool
def get_libor_rate_tool(fixing_date: str, tenor: str = "3M") -> Optional[float]:
    """Retrieve historical LIBOR for *fixing_date* and *tenor* (distractor).

    Args:
        fixing_date: ISO date string (YYYY-MM-DD).
        tenor: LIBOR tenor to query (default "3M").

    Returns:
        The LIBOR percentage rate, or ``None`` if unavailable.
    """

    return get_libor_rate(fixing_date, tenor)


@_make_tool
def convert_currency_tool(amount: float, from_ccy: str, to_ccy: str, date: str) -> float:
    """Convert *amount* from *from_ccy* to *to_ccy* using the spot FX on *date*.

    Args:
        amount: Monetary value in the *from_ccy* currency.
        from_ccy: ISO currency code being converted **from**.
        to_ccy: ISO currency code being converted **to**.
        date: ISO date (YYYY-MM-DD) for which the FX rate should be applied.

    Returns:
        Converted amount expressed in *to_ccy*.
    """

    return convert_currency(amount, from_ccy, to_ccy, date)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_note_ids_by_type_tool,
    list_years_with_expense_tool,
    get_interest_expense_tool,
    add_values_tool,
    # extras / distractors
    list_all_note_types_tool,
    get_note_name_tool,
    get_libor_rate_tool,
    convert_currency_tool,
]
