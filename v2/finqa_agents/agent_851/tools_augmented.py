"""
A richer collection of domain-level tools that sit on top of the *augmented* synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

These helpers intentionally require the agent to perform several hops.  For example, in order to
obtain the unrealised gain for 2006 the agent will have to:
   1. Resolve the natural-language name (or alias) of the instrument to its canonical `instrument_id`.
   2. Retrieve the carrying amount for that instrument and year.
   3. Retrieve the fair value for the same instrument and year.
   4. Compute the unrealised gain (fair – carrying).

Additional utility / distractor tools are provided so that the action space is larger than strictly
necessary.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # The file created by the augmented DB generator


def _fetch_one(query: str, params: Tuple) -> Tuple:
    """Run a query expected to return **one** row and return that row (tuple)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No record found for the given parameters: %s" % (params,))
    return row


# ---------------------------------------------------------------------------
# Public tool functions – the agent may call these via the TOOL interface
# ---------------------------------------------------------------------------

def resolve_instrument_id(name_or_alias: str) -> int:
    """
    Resolve a human-readable instrument *name* or *alias* to its unique `instrument_id`.

    Parameters
    ----------
    name_or_alias : str
        Any recognised name or alias such as "long-term debt" or "lt debt".

    Returns
    -------
    int
        The canonical instrument_id that can be used with other query tools.
    """
    # Try exact match in instruments table first
    try:
        (iid,) = _fetch_one(
            "SELECT instrument_id FROM instruments WHERE name = ? COLLATE NOCASE;",
            (name_or_alias,),
        )
        return int(iid)
    except ValueError:
        pass  # fall through to alias search

    # Search in aliases (case-insensitive)
    (iid,) = _fetch_one(
        "SELECT instrument_id FROM instrument_aliases WHERE alias = ? COLLATE NOCASE;",
        (name_or_alias,),
    )
    return int(iid)


def get_carrying_amount(instrument_id: int, year: int) -> float:
    """
    Return the carrying amount (in millions) for the specified instrument and year.
    """
    (amt,) = _fetch_one(
        "SELECT amount FROM debt_carrying_amounts WHERE instrument_id = ? AND year = ?;",
        (instrument_id, year),
    )
    return float(amt)


def get_fair_value(instrument_id: int, year: int) -> float:
    """
    Return the fair value (in millions) for the specified instrument and year.
    """
    (fv,) = _fetch_one(
        "SELECT fair_value FROM debt_fair_values WHERE instrument_id = ? AND year = ?;",
        (instrument_id, year),
    )
    return float(fv)


def compute_unrealized_gain(fair_value: float, carrying_amount: float) -> float:
    """
    Compute the unrealised gain (in millions) on the hedges of long-term debt.

    The value is rounded to one decimal place to replicate the source document’s formatting.
    """
    return round(fair_value - carrying_amount, 1)


# ---------------------------------------------------------------------------
# Additional (distractor / auxiliary) tools
# ---------------------------------------------------------------------------

def list_all_instruments() -> List[str]:
    """
    Return a list with the *names* of all instruments present in the database.
    This can mislead an agent if used incautiously.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM instruments ORDER BY name ASC;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_average_carrying_amount(instrument_id: int, start_year: int, end_year: int) -> float:
    """
    Return the average carrying amount between `start_year` and `end_year` inclusive.
    Not necessary for the main task, but available as a distractor utility.
    """
    if start_year > end_year:
        raise ValueError("start_year must be <= end_year")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT AVG(amount)
        FROM debt_carrying_amounts
        WHERE instrument_id = ? AND year BETWEEN ? AND ?;
        """,
        (instrument_id, start_year, end_year),
    )
    (avg_amt,) = cur.fetchone()
    conn.close()
    if avg_amt is None:
        raise ValueError("No data for the specified period.")
    return float(round(avg_amt, 2))


def get_total_notional_for_derivatives(instrument_id: int) -> float:
    """
    Returns the *total notional amount* (in millions) of all derivative contracts linked to a given
    instrument.  Purely a distractor – the main question does not need it.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT SUM(notional) FROM derivative_contracts WHERE instrument_id = ?;",
        (instrument_id,),
    )
    (total,) = cur.fetchone()
    conn.close()
    return 0.0 if total is None else float(round(total, 1))
