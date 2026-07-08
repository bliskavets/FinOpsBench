"""tools_augmented.py

High-level, human-oriented helper functions that expose carefully
restricted access to the augmented synthetic_finance.db database.
Each function is intended to be callable by an LLM-style agent that
cannot issue raw SQL.  The doc-strings therefore serve both as a formal
API contract and as natural-language guidance for the agent.

The design purposefully forces the agent to assemble the final answer in
multiple hops:

1. Identify the internal numeric ID of the required share classes
   ("Class A" and "Class B").
2. Query the year-end balances for each class for the required year.
3. Transform the two raw integers into the requested percentage format.

Additional helper tools – unrelated to the final answer – are provided
as potential distractions.
"""
from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional

DB_PATH = "synthetic_finance.db"  # path expected by the generators

###############################################################################
# Internal helpers (not exposed to the agent – no docstring → no visibility)
###############################################################################

def _connect():
    return sqlite3.connect(DB_PATH)


def _fetchone(query: str, params: tuple) -> Optional[sqlite3.Row]:
    conn = _connect()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetchall(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = _connect()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public TOOLS (exposed to the agent)
###############################################################################

def list_share_classes() -> List[Dict]:
    """Return a list with one entry per share class.

    Each entry is a dictionary containing:
        id  – internal numeric identifier (INT)
        name – human-readable name (TEXT) such as "Class A" or "Class B"
        has_voting_rights – 1 if the class carries voting rights, else 0
        has_economic_rights – 1 if the class carries economic rights, else 0

    The ordering of the list is not guaranteed.
    """
    rows = _fetchall("SELECT id, name, has_voting_rights, has_economic_rights FROM share_classes")
    return [dict(row) for row in rows]


def get_share_class_id_by_name(name: str) -> int:
    """Return the internal numeric identifier for the share class whose *name* matches
    exactly the supplied string (case-insensitive).

    Example: get_share_class_id_by_name("Class A")  →  1 (if that is the stored id).
    Raises ValueError if the class does not exist.
    """
    row = _fetchone(
        "SELECT id FROM share_classes WHERE LOWER(name) = LOWER(?)", (name,)  # case-insensitive
    )
    if row is None:
        raise ValueError(f"Share class '{name}' not found in database")
    return int(row["id"])


def get_year_end_balance(share_class_id: int, year: int) -> int:
    """Return the year-end *balance* (number of shares outstanding) for the given
    share_class_id and year (calendar year, e.g. 2017).
    Raises ValueError if no data is available.
    """
    row = _fetchone(
        """
        SELECT balance FROM share_balances
         WHERE share_class_id = ? AND year = ?
        """,
        (share_class_id, year),
    )
    if row is None:
        raise ValueError(
            f"No year-end balance found for share_class_id={share_class_id} in year {year}"
        )
    return int(row["balance"])


def calculate_percentage(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Return *numerator / denominator* as a percentage string rounded to *decimals*
    places.  The rounding mode emulates standard financial rounding (half away
    from zero).

    Example: calculate_percentage(422208, 706985, decimals=1) → "59.7%"
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage")
    percent_value = round((numerator / denominator) * 100.0 + 1e-8, decimals)
    return f"{percent_value}%"


# ---------------------------------------------------------------------------
# Noise / distraction tools (useful in other analyses but not required here)
# ---------------------------------------------------------------------------

def get_equity_events_for_class(
    share_class_id: int, start_date: str, end_date: str, limit: int = 20
) -> List[Dict]:
    """Return up to *limit* equity events for *share_class_id* whose event_date is
    between *start_date* and *end_date* (ISO-formatted "YYYY-MM-DD").  The
    result is a list of dictionaries with keys: id, event_type, event_date,
    shares_delta.
    """
    rows = _fetchall(
        """
        SELECT id, event_type, event_date, shares_delta
          FROM equity_events
         WHERE share_class_id = ?
           AND event_date BETWEEN ? AND ?
         ORDER BY event_date
         LIMIT ?
        """,
        (share_class_id, start_date, end_date, limit),
    )
    return [dict(row) for row in rows]


def count_equity_events(start_date: str, end_date: str) -> int:
    """Return a single integer: the total number of equity events recorded in the
    database whose *event_date* is between *start_date* and *end_date* (inclusive).
    This helper is **not** required to answer the balance-percentage question,
    but may be useful for other analyses.
    """
    row = _fetchone(
        "SELECT COUNT(*) AS cnt FROM equity_events WHERE event_date BETWEEN ? AND ?",
        (start_date, end_date),
    )
    return int(row["cnt"]) if row else 0
