"""tools_augmented.py – Extended toolbox for the *augmented* synthetic
finance database.

Compared with the minimal toolbox (`tools.py`) this module introduces an
explicit indirection layer between *segment names* and the internal primary key
used by the normalised schema.  Therefore, a correct solution has to perform at
least **two database hops** per factual datum:

    name → id  → earnings

Extra helpers unrelated to the golden path are also exposed so that an agent
faces a richer action space (and potential dead-ends).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers – *not* part of the public tool interface.
###############################################################################

def _run_single_value_query(sql: str, params: Tuple) -> int:
    """Execute a SELECT expected to yield exactly one numeric cell."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError("Query returned no rows – check your parameters.")

    return row[0]


def _run_fetchall_query(sql: str, params: Tuple = ()) -> list[tuple]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# PUBLIC TOOLS (exposed to the agent)
###############################################################################


def get_segment_id_by_name(segment_name: str) -> int:
    """Return the *internal* id of a business segment (case-insensitive).

    Parameters
    ----------
    segment_name : str
        Human-readable label such as "BlackRock" or "Treasury Services".

    Returns
    -------
    int
        Surrogate primary key of the requested segment.
    """
    sql = "SELECT id FROM segments WHERE lower(name) = lower(?);"
    return _run_single_value_query(sql, (segment_name,))


def get_segment_earnings_million_usd(segment_id: int, fiscal_year: int) -> int:
    """Fetch earnings (*millions USD*) for *segment_id* & *year*.

    Raises a ValueError if the record does not exist."""
    sql = (
        "SELECT amount_millions FROM earnings "
        "WHERE segment_id = ? AND fiscal_year = ?;"
    )
    return _run_single_value_query(sql, (segment_id, fiscal_year))


def add_numbers(numbers: List[int]) -> int:
    """Return the arithmetic sum of *numbers*.

    The helper is intentionally simplistic but forces the agent to explicitly
    compose primitive facts rather than obtaining the answer in a single call.
    """
    if not numbers:
        raise ValueError("'numbers' must contain at least one element")
    return sum(numbers)

# ---------------------------------------------------------------------------
# Distractor helpers – they look useful yet are *not* required for the golden
# path.  They are included to expand the action space and make the benchmark
# more challenging for tool-calling agents.
# ---------------------------------------------------------------------------

def list_all_segment_names() -> List[str]:
    """Return a list with the names of every business segment available."""
    rows = _run_fetchall_query("SELECT name FROM segments ORDER BY name;")
    return [r[0] for r in rows]


def get_currency_multiplier_to_usd(currency_code: str) -> float:
    """Return how many *USD* one unit of *currency_code* is worth (e.g. EUR).

    Note: the augmented database stores a *multiplier_to_usd* so that
    amount_native * multiplier = amount_usd.
    """
    sql = "SELECT multiplier_to_usd FROM currencies WHERE code = ?;"
    return float(_run_single_value_query(sql, (currency_code,)))


def convert_amount(amount_native: float, currency_code: str) -> float:
    """Convert *amount_native* in *currency_code* to USD using table rates."""
    multiplier = get_currency_multiplier_to_usd(currency_code)
    return amount_native * multiplier

###############################################################################
# __all__ – what gets imported when an agent does `from tools_augmented import *`
###############################################################################

__all__ = [
    "get_segment_id_by_name",
    "get_segment_earnings_million_usd",
    "add_numbers",
    # Distractors
    "list_all_segment_names",
    "get_currency_multiplier_to_usd",
    "convert_amount",
]
