"""tools_augmented.py – High-level helpers on top of the augmented
SQLite database produced by `synthetic_db_generator_augmented.py`.

The philosophy of this module is to expose *small*, *single-purpose* helpers
that an LLM agent can chain together.  No single helper reveals the final
answer outright – the agent must compose several of them.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location expected by the tests


def _open_ro_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a read-only SQLite connection using URI mode."""
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Primitive lookup helpers – the building blocks for multi-hop reasoning
# ---------------------------------------------------------------------------

def find_change_id_for_year(year: int, direction: str | None = None) -> int:
    """
    Return the *id* from `investing_activity_changes` that corresponds to the
    specified *year*.  When *direction* is given ("increase" or "decrease") the
    function ensures that the headline record matches the desired direction.

    Example:
        change_id = find_change_id_for_year(2003, direction="increase")
    """
    with _open_ro_connection() as conn:
        cur = conn.cursor()
        if direction is None:
            cur.execute(
                """
                SELECT id FROM investing_activity_changes
                WHERE year = ?
                """,
                (year,),
            )
        else:
            cur.execute(
                """
                SELECT id FROM investing_activity_changes
                WHERE year = ? AND direction = ?
                """,
                (year, direction),
            )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No investing-activity change found for year {year} with direction {direction}."
            )
        return row[0]


def get_headline_change_amount(change_id: int) -> float:
    """
    Return the *absolute* headline amount (in millions) for a given change_id.

    Example:
        amount = get_headline_change_amount(42)  # ➜ 88.1
    """
    with _open_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT absolute_amount_million
            FROM investing_activity_changes
            WHERE id = ?
            """,
            (change_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"change_id {change_id} not found in investing_activity_changes.")
        return row[0]


# ---------------------------------------------------------------------------
# Cause catalogue helpers
# ---------------------------------------------------------------------------

def get_cause_ids_by_keyword(keyword: str) -> List[int]:
    """
    Return a list of *cause_id* values whose `name` contains the given keyword
    (case-insensitive).  Useful when the caller first wants to identify a cause
    and *then* look up its contribution in different years.
    """
    with _open_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM causes
            WHERE LOWER(name) LIKE '%' || LOWER(?) || '%'
            """,
            (keyword,),
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]


def list_causes_for_change(change_id: int) -> List[Tuple[int, str, float]]:
    """
    Return a list of tuples ``(cause_id, cause_name, amount_million)`` for *all*
    breakdown rows associated with the provided *change_id*.
    """
    with _open_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.id, c.name, cb.amount_million
            FROM change_breakdown   cb
            JOIN causes             c  ON c.id = cb.cause_id
            WHERE cb.change_id = ?
            ORDER BY c.name
            """,
            (change_id,),
        )
        return cur.fetchall()


def get_breakdown_amount(change_id: int, cause_id: int) -> float:
    """
    Return the *amount_million* credited to a specific *(change_id, cause_id)*
    pair.  Raises if no such row exists.
    """
    with _open_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_million
            FROM change_breakdown
            WHERE change_id = ? AND cause_id = ?
            """,
            (change_id, cause_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No breakdown entry for change_id={change_id} and cause_id={cause_id}."
            )
        return row[0]

# ---------------------------------------------------------------------------
# Convenience wrappers (one hop less but still multi-step overall)
# ---------------------------------------------------------------------------

def get_breakdown_amount_by_keyword(year: int, keyword: str, direction: str | None = None) -> float:
    """
    A convenience helper that *combines* three primitive steps:
        1) locate the change_id for *year* (+ optional direction filter),
        2) find *all* cause_id values whose name matches *keyword*,
        3) sum their corresponding amounts for that change.

    If multiple causes match the keyword their amounts are **added together**.
    """
    change_id = find_change_id_for_year(year, direction=direction)
    matching_cause_ids = get_cause_ids_by_keyword(keyword)
    if not matching_cause_ids:
        raise ValueError(f"No causes matching '{keyword}' found in catalogue.")

    total = 0.0
    for cid in matching_cause_ids:
        try:
            total += get_breakdown_amount(change_id, cid)
        except ValueError:
            # The cause exists but is not linked to this particular change_id.
            # That is fine – just skip.
            continue
    return total

# ---------------------------------------------------------------------------
# Some deliberately misleading / superfluous utilities (decoys)
# ---------------------------------------------------------------------------

def list_years_with_increase() -> List[int]:
    """Return all years where the direction is recorded as 'increase'."""
    with _open_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT year FROM investing_activity_changes
            WHERE direction = 'increase'
            ORDER BY year
            """
        )
        return [row[0] for row in cur.fetchall()]


def get_total_breakdown_for_change(change_id: int) -> float:
    """
    Sum *all* breakdown rows for a change_id.  Helpful as validation but may
    confuse an agent because the sum can be negative if some causes are
    offsets (see the negative 'minor tooling upgrades' decoy for 2003).
    """
    with _open_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount_million) FROM change_breakdown WHERE change_id = ?
            """,
            (change_id,),
        )
        (total,) = cur.fetchone()
        return total if total is not None else 0.0
