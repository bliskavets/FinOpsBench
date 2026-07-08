import sqlite3
from typing import List, Tuple

"""
Extended toolset built atop the *augmented* synthetic_finance.db schema.
These abstractions purposefully expose information in modular chunks so
that solving the target task may require multiple hops / tool calls.
All SQL is hidden from the outside world; the only public interface is
through the functions declared in the __all__ list at the bottom.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed) --------------------------------------------
# ---------------------------------------------------------------------------

def _get_conn():
    """Return a new SQLite connection (caller must close)."""
    return sqlite3.connect(DB_PATH)


def _get_entity_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM entities WHERE LOWER(name)=LOWER(?)", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Entity '{name}' not found in database.")
    return int(row[0])


def _get_date_id(cur: sqlite3.Cursor, date_text: str) -> int:
    cur.execute("SELECT id FROM dates WHERE LOWER(date_text)=LOWER(?)", (date_text,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Date '{date_text}' not present in database.")
    return int(row[0])


def _fetch_cum_value(cur: sqlite3.Cursor, entity_id: int, date_id: int) -> float:
    cur.execute(
        """
        SELECT cumulative_value
        FROM cumulative_returns
        WHERE entity_id=? AND date_id=?
        """,
        (entity_id, date_id),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError("No cumulative value for given entity/date combo.")
    return float(row[0])

# ---------------------------------------------------------------------------
# Public Tools --------------------------------------------------------------
# ---------------------------------------------------------------------------

def list_all_entities() -> List[str]:
    """Return the list of *all* entity names present in the database."""
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM entities ORDER BY name ASC")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_entity_category(entity_name: str) -> str:
    """Return the category string associated with *entity_name* (e.g. 'equity')."""
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT category FROM entities WHERE LOWER(name)=LOWER(?)", (entity_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown entity '{entity_name}'.")
        return str(row[0])
    finally:
        conn.close()


def list_available_dates() -> List[str]:
    """Return every date string that exists in the `dates` table (ascending)."""
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT date_text FROM dates ORDER BY year, month, day")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def fetch_cumulative_value(entity_name: str, date_text: str) -> float:
    """Return cumulative $ value for *entity_name* on *date_text*.

    This is a thin abstraction around the underlying tables.
    """
    conn = _get_conn()
    try:
        cur = conn.cursor()
        eid = _get_entity_id(cur, entity_name)
        did = _get_date_id(cur, date_text)
        val = _fetch_cum_value(cur, eid, did)
        return val
    finally:
        conn.close()


def calculate_percentage_return(
    entity_name: str, start_date: str, end_date: str
) -> float:
    """Compute cumulative percentage return for *entity_name* between two dates.

    The formula is (final - initial)/initial * 100.
    The result is rounded to two decimal places.
    """
    initial_val = fetch_cumulative_value(entity_name, start_date)
    final_val = fetch_cumulative_value(entity_name, end_date)
    pct = (final_val - initial_val) / initial_val * 100.0
    return round(pct, 2)


def difference_between_two_returns(
    entity_a: str, entity_b: str, start_date: str, end_date: str
) -> float:
    """Return the difference (A minus B) in cumulative percentage returns.

    This is basically a one-call helper that chains calculate_percentage_return
    twice.  It can be useful but also provides a potential distraction if an
    agent feeds the wrong *entity_a*/*entity_b* into it.
    """
    ret_a = calculate_percentage_return(entity_a, start_date, end_date)
    ret_b = calculate_percentage_return(entity_b, start_date, end_date)
    return round(ret_a - ret_b, 2)


# Re-export -----------------------------------------------------------------
__all__ = [
    "list_all_entities",
    "get_entity_category",
    "list_available_dates",
    "fetch_cumulative_value",
    "calculate_percentage_return",
    "difference_between_two_returns",
]
