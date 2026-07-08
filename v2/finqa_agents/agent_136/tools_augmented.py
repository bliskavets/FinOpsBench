"""tools_augmented.py
---------------------------------
A richer collection of helper functions ("tools") that operate on the **augmented**
SQLite database produced by `synthetic_db_generator_augmented.py`.

The aim is to force an agent to compose several function calls – jumping
through event and category indirections – in order to reach the numbers needed
for the final calculation.

NB: Direct SQL access is *not* exposed.  All interaction must occur through the
API below.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Union, Optional

_DB_PATH: str = "synthetic_finance.db"  # default location created by generator

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------


def _open_conn() -> sqlite3.Connection:
    """Open a read-only SQLite connection (auto-commits turned off)."""
    # `mode=ro` is used to make accidental writes fail.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tools intended for agent consumption
# ---------------------------------------------------------------------------

# 1. EVENT-LEVEL TOOLS


def list_events() -> List[str]:
    """Return the names of all accounting events captured in the database."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM events ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_event_id_by_name(event_name: str) -> Optional[int]:
    """Translate a human-readable event name into its internal ID.

    Returns `None` if the event is not found (rather than throwing).
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM events WHERE name = ?", (event_name,))
    row = cur.fetchone()
    conn.close()
    return int(row[0]) if row else None


# 2. CATEGORY-LEVEL TOOLS


def list_adjustment_categories() -> List[str]:
    """Return a list like ['gross', 'net', 'tax', 'other']."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM adjustment_categories ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> Optional[int]:
    """Get the internal ID of an adjustment category (or `None` if missing)."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM adjustment_categories WHERE name = ?", (category_name,))
    row = cur.fetchone()
    conn.close()
    return int(row[0]) if row else None


# 3. ADJUSTMENT-LEVEL TOOLS


def get_adjustment_amount_for_event(event_id: int, category_id: int, *, currency: str = "USD") -> float:
    """Return the *first* matching adjustment amount for an (event, category).

    Parameters
    ----------
    event_id : int
        Primary-key from the `events` table.
    category_id : int
        Primary-key from the `adjustment_categories` table.
    currency : str, default 'USD'
        Filter results to the specified currency, allowing multiple currency
        rows in the DB (adds realistic noise).
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM adjustments
        WHERE event_id = ? AND category_id = ? AND currency = ?
        LIMIT 1
        """,
        (event_id, category_id, currency),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No adjustment found for event_id {event_id}, category_id {category_id}, currency {currency}."
        )
    return float(row[0])


def list_adjustments_for_event(event_name: str) -> List[Tuple[str, float]]:
    """Convenience wrapper that dumps *(category_name, amount)* pairs for a given event."""
    event_id = get_event_id_by_name(event_name)
    if event_id is None:
        raise ValueError(f"Event '{event_name}' not present in database.")

    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT ac.name, a.amount
        FROM adjustments AS a
        JOIN adjustment_categories AS ac ON a.category_id = ac.id
        WHERE a.event_id = ? AND a.currency = 'USD'
        ORDER BY ac.name
        """,
        (event_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [(cat, float(amount)) for cat, amount in rows]


# 4. NUMERIC UTILITY TOOLS  ---------------------------------------------------


def absolute_value(number: Union[int, float]) -> float:
    """Return the absolute (non-negative) value of *number*."""
    return abs(number)


def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float], *, rounding: int = 1) -> str:
    """Return a human-friendly percentage string – e.g. "12.7%".

    A `ZeroDivisionError` is raised if *denominator* equals 0.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    pct = (numerator / denominator) * 100
    return f"{pct:.{rounding}f}%"


# 5. CURRENCY REFERENCE (pure distraction) ------------------------------------


def fetch_currency_full_name(code: str) -> Optional[str]:
    """Return the full ISO-4217 currency name (e.g., 'USD' → 'United States Dollar')."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT full_name FROM currencies WHERE code = ?", (code.upper(),))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None
