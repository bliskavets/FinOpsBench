import sqlite3
from typing import List, Tuple, Dict, Optional

"""
A richer toolkit that sits on top of the *augmented* synthetic_finance.db.
Every function is a **tool** that an agent can invoke.  The helper utilities
are prefixed with an underscore so that they are *not* exposed as tools.

Primary tables used here:
1. indices (id, name, provider, sector, inception)
2. index_prices (index_id, date, closing_price, cumulative_return_val)
3. holidays (country, day, name)         # <- mostly irrelevant / noise

Design goals for this toolkit
-----------------------------
* Multi-hop retrieval: users typically go (name ➜ id) then (id + date ➜ value).
* Some functions purposely give *partial* answers so that agents need to chain
  two or more tools together.
* A couple of distraction tools are provided that interact with the `holidays`
  table – these are **useless** for the main task but may entice a naive agent
  to explore dead-ends.
"""

DB_PATH = "synthetic_finance.db"  # Shared path for the augmented DB

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as public tools)
# ---------------------------------------------------------------------------

def _connect():
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tool functions start here
# ---------------------------------------------------------------------------

def search_indices(keyword: str) -> List[Dict]:
    """Search for indices whose *name* contains the given keyword (case-insensitive).

    Returns a list of dictionaries with keys: id, name, provider, sector.
    The agent can use the returned *id* for more specialised look-ups.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, name, provider, sector
            FROM indices
            WHERE LOWER(name) LIKE '%' || LOWER(?) || '%'
            ORDER BY name;
            """,
            (keyword,),
        )
        rows = cur.fetchall()
        result = [
            {"id": row[0], "name": row[1], "provider": row[2], "sector": row[3]} for row in rows
        ]
        return result
    finally:
        conn.close()


def get_index_id_by_exact_name(index_name: str) -> int:
    """Return the primary-key *id* of an index given its exact name (case-insensitive)."""
    row = _fetch_one(
        "SELECT id FROM indices WHERE LOWER(name) = LOWER(?);",
        (index_name,),
    )
    if row is None:
        raise ValueError(f"Index named '{index_name}' not found.")
    return int(row[0])


def list_year_end_dates(index_id: int) -> List[str]:
    """List all year-end (31-Dec-YYYY) dates available for a given index id."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT date FROM index_prices
            WHERE index_id = ? AND substr(date, 6) = '12-31'
            ORDER BY date;
            """,
            (index_id,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_cumulative_value(index_id: int, date: str) -> float:
    """Fetch the *cumulative_return_val* for a given index_id on a specific date."""
    row = _fetch_one(
        """
        SELECT cumulative_return_val
        FROM index_prices
        WHERE index_id = ? AND date = ?;
        """,
        (index_id, date),
    )
    if row is None:
        raise ValueError(f"No cumulative value for index_id={index_id} on {date}.")
    return float(row[0])


def compute_return_percentage(initial_value: float, final_value: float) -> float:
    """Compute percentage return given initial & final values."""
    if initial_value == 0:
        raise ZeroDivisionError("Initial value cannot be zero.")
    return (final_value - initial_value) / initial_value * 100.0

# ---------------------------------------------------------------------------
# Distraction / supplementary tools (not needed for the correct answer)
# ---------------------------------------------------------------------------

def get_holiday_name(country_code: str, day: str) -> str:
    """Return the holiday's English name for a given country & date (YYYY-MM-DD)."""
    row = _fetch_one(
        "SELECT name FROM holidays WHERE country = ? AND day = ?;",
        (country_code, day),
    )
    if row is None:
        raise ValueError("No holiday recorded for that country/date.")
    return str(row[0])


def list_all_indices() -> List[str]:
    """Return a simple list of every index name in the database (alphabetical)."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM indices ORDER BY name;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()
