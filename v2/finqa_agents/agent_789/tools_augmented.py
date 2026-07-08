"""tools_augmented.py

Higher-level helper functions ("tools") tailored for the *augmented* v2
synthetic database (see `synthetic_db_generator_augmented.py`).  The aim
is to expose *small, composable* operations so that an LLM agent must
chain several tool invocations – and potentially navigate around decoy
information – before it can derive the final answer.

***Database recap***
• dates(id, month, year)
• instruments(id, name)
• events(id, date_id, instrument_id, description)
• rates(id, event_id, rate_type, rate_value_pct)

Environment variable `SYNTHETIC_FINANCE_DB` (defaults to
"synthetic_finance.db") controls which SQLite file the tools talk to.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Configuration & internal helpers (NOT exported as tools)
# ---------------------------------------------------------------------------

_DB_FILE = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _conn() -> sqlite3.Connection:  # noqa: D401
    if not os.path.exists(_DB_FILE):
        raise FileNotFoundError(
            f"Database file '{_DB_FILE}' not found. Did you run the generator?"
        )

    # Enable FK to guard against accidental corruption during queries.
    conn = sqlite3.connect(_DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# -----------------------------
# SQL convenience wrappers
# -----------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:  # noqa: D401
    with _conn() as c:
        cur = c.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:  # noqa: D401
    rows = _fetchall(query, params)
    return None if not rows else rows[0]


# ---------------------------------------------------------------------------
# Exposed tools – *only* these symbols appear in __all__ for easy discovery
# ---------------------------------------------------------------------------

def list_events_by_date(month: str, year: int) -> List[int]:  # noqa: D401
    """Return **all** event IDs that occurred in the given month & year.

    Example
    -------
    >>> list_events_by_date("august", 2012)
    [1, 3]  # (IDs will differ depending on seeding order)
    """
    rows = _fetchall(
        """
        SELECT e.id
          FROM events e
          JOIN dates d ON d.id = e.date_id
         WHERE LOWER(d.month) = LOWER(?)
           AND d.year = ?;
        """,
        (month, year),
    )
    return [r[0] for r in rows]


def get_instrument_for_event(event_id: int) -> str:  # noqa: D401
    """Return the *name* of the instrument tied to a given `event_id`."""
    row = _fetchone(
        """
        SELECT i.name
          FROM instruments i
          JOIN events e ON e.instrument_id = i.id
         WHERE e.id = ?;
        """,
        (event_id,),
    )
    if row is None:
        raise ValueError(f"No instrument found for event_id={event_id}.")
    return str(row[0])


def get_rate_for_event(event_id: int, rate_type: str = "effective") -> float:  # noqa: D401
    """Return the *first* rate of a given `rate_type` for an `event_id`."""
    row = _fetchone(
        """
        SELECT rate_value_pct
          FROM rates
         WHERE event_id = ? AND LOWER(rate_type) = LOWER(?)
         ORDER BY id ASC
         LIMIT 1;
        """,
        (event_id, rate_type),
    )
    if row is None:
        raise ValueError(
            f"No rate of type '{rate_type}' found for event_id={event_id}."
        )
    return float(row[0])


# -------------- Convenience arithmetic helpers (carry-over) --------------

def compute_difference(old_rate: float, new_rate: float) -> float:  # noqa: D401
    """Return *new_rate − old_rate* expressed in percentage points."""
    return new_rate - old_rate


def format_percentage(value: float) -> str:  # noqa: D401
    """Pretty-format a numeric difference with sign and two decimals."""
    sign = "" if value < 0 else "+"
    return f"{sign}{value:.2f}%"


# -----------------------------
# *Decoy / distraction* tools
# -----------------------------


def list_all_instruments() -> List[str]:  # noqa: D401
    """Return names of *all* instruments in the database (could mislead)."""
    rows = _fetchall("SELECT name FROM instruments ORDER BY id ASC;")
    return [r[0] for r in rows]


def get_stated_rate_for_event(event_id: int) -> Optional[float]:  # noqa: D401
    """Return the *stated* (coupon) rate for an event, if available."""
    try:
        return get_rate_for_event(event_id, "stated")
    except ValueError:
        return None


__all__ = [
    # Core traversal helpers
    "list_events_by_date",
    "get_instrument_for_event",
    "get_rate_for_event",
    # Arithmetic utils
    "compute_difference",
    "format_percentage",
    # Decoys (still legitimate but unnecessary for the true solution)
    "list_all_instruments",
    "get_stated_rate_for_event",
]
