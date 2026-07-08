import sqlite3
from pathlib import Path
from typing import Optional, List

"""
Augmented tools exposing *just granular enough* primitives so that an agent must
chain several of them to obtain a cumulative-return figure.  The direct helper
used in the minimal environment (value-by-name-and-date) is **not** provided
anymore.  Instead the agent has to:

   1) translate a company / index name into its internal *entity_id*;
   2) translate an "MM/DD/YYYY" string into a *date_id*;
   3) query the value via the pair (entity_id, date_id);
   4) finally compute the percentage change.

A handful of auxiliary / distracting tools are included as well to enlarge the
search space.
"""

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _open_conn(db_path: Optional[Path] = None):
    """Open the SQLite database in read-only mode, failing loudly if absent."""
    p = Path(db_path) if db_path is not None else _DB_PATH
    return sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Core task-relevant primitives
# ---------------------------------------------------------------------------

def get_entity_id(entity_name: str, db_path: Optional[str] = None) -> int:
    """Return the internal *id* for a given entity (case-insensitive match)."""
    name_norm = entity_name.lower().strip()
    with _open_conn(db_path) as conn:
        cur = conn.execute(
            "SELECT id FROM entities WHERE name = ?;",
            (name_norm,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Entity '{entity_name}' not found in database.")
        return int(row[0])

def get_date_id(date_str: str, db_path: Optional[str] = None) -> int:
    """Return the internal *id* for a reporting date like "12/31/2015"."""
    with _open_conn(db_path) as conn:
        cur = conn.execute(
            "SELECT id FROM dates WHERE date = ?;",
            (date_str,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Date '{date_str}' not present in database.")
        return int(row[0])

def get_cumulative_return_value_by_ids(entity_id: int, date_id: int, db_path: Optional[str] = None) -> float:
    """Return the cumulative-return index for (*entity_id*, *date_id*)."""
    with _open_conn(db_path) as conn:
        cur = conn.execute(
            """
            SELECT value
            FROM cumulative_returns
            WHERE entity_id = ? AND date_id = ?;
            """,
            (entity_id, date_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No cumulative-return value for entity_id={entity_id} and date_id={date_id}."
            )
        return float(row[0])

# ---------------------------------------------------------------------------
# Utility helper shared with agents & evaluation code
# ---------------------------------------------------------------------------

def percentage_change(start_value: float, end_value: float, precision: int = 2) -> str:
    """Return percentage change formatted with *precision* decimals plus "%"."""
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero to compute percentage change")
    pct = (end_value - start_value) / start_value * 100.0
    return f"{pct:.{precision}f}%"

# ---------------------------------------------------------------------------
# Extra / distracting helpers (not needed for the golden path)
# ---------------------------------------------------------------------------

def list_all_entities(db_path: Optional[str] = None) -> List[str]:
    """Return the canonical names of every entity stored in the database."""
    with _open_conn(db_path) as conn:
        cur = conn.execute("SELECT name FROM entities ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]

def get_sector(entity_name: str, db_path: Optional[str] = None) -> str:
    """Return the (irrelevant) sector label for *entity_name* if present."""
    ent_id = get_entity_id(entity_name, db_path)
    with _open_conn(db_path) as conn:
        cur = conn.execute(
            "SELECT sector FROM sectors WHERE entity_id = ?;",
            (ent_id,),
        )
        row = cur.fetchone()
        if row is None:
            return "Unknown"
        return row[0]

__all__ = [
    "get_entity_id",
    "get_date_id",
    "get_cumulative_return_value_by_ids",
    "percentage_change",
    "list_all_entities",
    "get_sector",
]