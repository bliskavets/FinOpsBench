import sqlite3
from pathlib import Path
from typing import List, Optional

"""
Augmented tool-set for interacting with the *augmented* synthetic finance
SQLite database produced by *synthetic_db_generator_augmented.py*.

Compared with *tools.py* (basic version), the underlying schema now contains
an explicit *indices* master table and a separate *valuations* table that
references it through an `index_id` foreign-key.  Direct access to the DB is
still **NOT** exposed to the agent; instead, higher-level helper utilities
wrap the required SQL queries.
"""

# ---------------------------------------------------------------------------
# Location of the database file (resolved lazily at run-time)
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a *read-only* SQLite connection to the database file."""
    # `check_same_thread=False` because tools might be invoked from async envs
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, check_same_thread=False)


def _fetch_single_value(cur: sqlite3.Cursor, sql: str, params: tuple) -> Optional[float]:
    cur.execute(sql, params)
    row = cur.fetchone()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Public tools (available to the agent)
# ---------------------------------------------------------------------------

def find_index_id(index_name: str) -> int:
    """Return the *numeric* identifier (`id`) of an index given its name.

    Parameters
    ----------
    index_name : str
        Human-readable name of the index (case-insensitive).

    Returns
    -------
    int
        Database identifier of the requested index.

    Raises
    ------
    ValueError
        If the index cannot be found in the *indices* table.
    """
    conn = _get_connection()
    cur = conn.cursor()
    idx_id = _fetch_single_value(
        cur,
        "SELECT id FROM indices WHERE name = ?",  # names are stored in lower-case
        (index_name.lower(),),
    )
    conn.close()
    if idx_id is None:
        raise ValueError(f"Index '{index_name}' not present in the database.")
    return int(idx_id)


def get_valuation_by_index_id(index_id: int, valuation_date: str) -> float:
    """Retrieve the cumulative-return value for a given `index_id` and date.

    Parameters
    ----------
    index_id : int
        Primary-key of the index (obtained via `find_index_id`).
    valuation_date : str
        Date in the format ``YYYY-MM-DD`` (e.g., ``"2012-12-31"``).

    Returns
    -------
    float
        Cumulative-return figure for the index on the specified date.

    Raises
    ------
    ValueError
        If no valuation exists for the given `(index_id, date)` pair.
    """
    conn = _get_connection()
    cur = conn.cursor()
    val = _fetch_single_value(
        cur,
        "SELECT value FROM valuations WHERE index_id = ? AND valuation_date = ?",
        (index_id, valuation_date),
    )
    conn.close()
    if val is None:
        raise ValueError(
            f"No valuation found for index_id={index_id} on {valuation_date}."
        )
    return float(val)


def calculate_percentage_growth(start_value: float, end_value: float) -> float:
    """Compute *percentage* growth between two numeric values.

    Formula::

        ((end_value - start_value) / start_value) * 100

    The raw float is returned without rounding to retain full precision.
    """
    if start_value == 0:
        raise ValueError("Start value must be non-zero when computing growth.")
    return ((end_value - start_value) / start_value) * 100.0

# ---------------------------------------------------------------------------
# Additional (mostly distractor) utilities
# ---------------------------------------------------------------------------

def list_indices_by_category(category: str) -> List[str]:
    """Return a list of index names that belong to the provided *category*.

    Example categories include ``"equity"``, ``"crypto"``, or ``"fixed-income"``.
    The call may be *useful* for exploration but is **not** needed to answer
    the main question.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM indices WHERE category = ?", (category.lower(),))
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_latest_available_valuation(index_name: str) -> float:
    """Return the most recent valuation entry for *index_name* (any date).

    Provided as a convenience helper; it is **not** required for the target
    calculation, but an agent may call it out of curiosity.
    """
    idx_id = find_index_id(index_name)
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM valuations
        WHERE index_id = ?
        ORDER BY valuation_date DESC
        LIMIT 1;
        """,
        (idx_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No valuations found for index '{index_name}'.")
    return float(row[0])