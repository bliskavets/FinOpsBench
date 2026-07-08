"""tools_augmented.py
Augmented set of task-oriented helper functions that abstract away the
(relatively complex) SQLite schema created by *synthetic_db_generator_augmented.py*.

The goal is to require the agent to perform **multiple reasoning hops** to
arrive at the final answer.  Access to the raw database is *not* provided; all
interaction must occur through the tools defined below.

Internal helpers (prefixed with an underscore) are *not* exposed to the agent.
Only functions listed in __all__ are available for tool-calling agents.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional

__all__ = [
    "list_available_instruments",
    "get_instrument_id",
    "get_fiscal_year_id",
    "fetch_one_day_var",
    "compute_difference",
    # distraction helpers
    "get_random_commentary",
]

###############################################################################
# Internal DB helpers (NOT EXPOSED)
###############################################################################

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _connect():
    conn = sqlite3.connect(_DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _query_single(query: str, params: tuple) -> Optional[sqlite3.Row]:
    conn = _connect()
    try:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


###############################################################################
# Public tool functions (visible to the agent)
###############################################################################

def list_available_instruments() -> List[str]:
    """Return all instrument names present in the database sorted alphabetically."""
    conn = _connect()
    try:
        cur = conn.execute("SELECT name FROM instrument_type ORDER BY name;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_instrument_id(instrument_name: str) -> int:
    """Return the internal *instrument_id* corresponding to *instrument_name*.

    Example
    -------
    >>> iid = get_instrument_id("interest rate instruments")
    3
    """
    row = _query_single(
        "SELECT id FROM instrument_type WHERE LOWER(name) = LOWER(?)",
        (instrument_name,),
    )
    if row is None:
        raise ValueError(f"Instrument '{instrument_name}' not found.")
    return int(row["id"])


def get_fiscal_year_id(year: int) -> int:
    """Return the internal primary key for a given *fiscal year* (e.g., 2018)."""
    row = _query_single("SELECT id FROM fiscal_year WHERE year = ?", (year,))
    if row is None:
        raise ValueError(f"Fiscal year {year} not found in database.")
    return int(row["id"])


def fetch_one_day_var(instrument_id: int, fiscal_year_id: int) -> float:
    """Return the **one-day VaR fair-value impact** (in millions) for the specific
    *(instrument_id, fiscal_year_id)* pair.

    Parameters
    ----------
    instrument_id : int
        Primary key from *instrument_type* table.
    fiscal_year_id : int
        Primary key from *fiscal_year* table.

    Returns
    -------
    float
        Fair-value impact measured in millions.
    """
    row = _query_single(
        """
        SELECT fair_value_mv FROM var_measure
        WHERE instrument_id = ?
          AND fiscal_year_id = ?
          AND metric = 'one-day VaR'
        """,
        (instrument_id, fiscal_year_id),
    )
    if row is None:
        raise ValueError(
            "No one-day VaR record for instrument_id=%s, fiscal_year_id=%s"
            % (instrument_id, fiscal_year_id)
        )
    return float(row["fair_value_mv"])


def compute_difference(new_value: float, old_value: float) -> float:
    """Return *new_value − old_value* rounded to one decimal place."""
    return round(new_value - old_value, 1)


###############################################################################
# Distraction / supplementary tools (do NOT help answer the target question)
###############################################################################

def get_random_commentary(instrument_name: str) -> str:
    """Return an arbitrary qualitative note for *instrument_name*.

    This tool is *irrelevant* for numerical tasks but may distract an agent that
    does not follow a disciplined tool-usage strategy.
    """
    conn = _connect()
    try:
        iid_row = conn.execute(
            "SELECT id FROM instrument_type WHERE LOWER(name) = LOWER(?)",
            (instrument_name,),
        ).fetchone()
        if iid_row is None:
            raise ValueError(f"Instrument '{instrument_name}' not found.")
        iid = iid_row[0]
        note_row = conn.execute(
            "SELECT note FROM commentary WHERE instrument_id = ? ORDER BY RANDOM() LIMIT 1;",
            (iid,),
        ).fetchone()
        if note_row is None:
            return "No commentary available."
        return note_row[0]
    finally:
        conn.close()
