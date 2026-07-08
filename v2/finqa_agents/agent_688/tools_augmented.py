import sqlite3
from typing import List, Dict, Optional

# Path to the *augmented* SQLite DB that synthetic_db_generator_augmented.py creates
DEFAULT_DB_PATH = "synthetic_finance.db"

############################################
# ---------- Low-level helper API ---------
############################################

def _execute_query(query: str, params: tuple = (), db_path: str = DEFAULT_DB_PATH):
    """Run *read-only* SELECT statements and return cursor.fetchall() list."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

############################################
# ---------------- Tools ------------------
############################################

# 1. Discovery helpers ­–––––––––––––––––––

def list_all_grants() -> List[Dict]:
    """Return meta-data for *every* equity grant in the database.

    Each list item is a dict with keys: grant_id, grant_date, description,
    fair_value_million, notes.
    """
    rows = _execute_query("SELECT grant_id, grant_date, description, fair_value_million, notes FROM grants")
    return [
        {
            "grant_id": r[0],
            "grant_date": r[1],
            "description": r[2],
            "fair_value_million": r[3],
            "notes": r[4],
        }
        for r in rows
    ]

def find_grant_ids_by_date(date_iso: str) -> List[int]:
    """Return list of grant_id(s) that match an exact grant_date (ISO ‘YYYY-MM-DD’)."""
    rows = _execute_query("SELECT grant_id FROM grants WHERE grant_date = ?", (date_iso,))
    return [r[0] for r in rows]

def find_grant_ids_by_keyword(keyword: str) -> List[int]:
    """Return grant_id(s) whose *description* LIKE the supplied keyword (case-insensitive)."""
    like = f"%{keyword.lower()}%"
    rows = _execute_query(
        "SELECT grant_id FROM grants WHERE lower(description) LIKE ?", (like,)
    )
    return [r[0] for r in rows]

# 2. Grant-level metrics ­–––––––––––––––––

def get_grant_fair_value_million(grant_id: int) -> Optional[float]:
    """Return the *total* fair value (in millions USD) recorded for a grant."""
    rows = _execute_query(
        "SELECT fair_value_million FROM grants WHERE grant_id = ?", (grant_id,)
    )
    return None if not rows else float(rows[0][0])

# 3. Component-level access ­––––––––––––––

def list_components_for_grant(grant_id: int) -> List[Dict]:
    """Return every component row for the specified grant (list of dict)."""
    rows = _execute_query(
        "SELECT component_name, amount_million FROM grant_components WHERE grant_id = ?",
        (grant_id,),
    )
    return [{"component_name": r[0], "amount_million": r[1]} for r in rows]

def get_component_amount_million(grant_id: int, component_name: str) -> Optional[float]:
    """Return the amount (in millions) for a *specific* component if present."""
    rows = _execute_query(
        "SELECT amount_million FROM grant_components WHERE grant_id = ? AND component_name = ?",
        (grant_id, component_name),
    )
    return None if not rows else float(rows[0][0])

# 4. Simple math utilities (stateless) ­––––

def difference(minuend: float, subtrahend: float) -> float:
    """Return minuend – subtrahend."""
    return minuend - subtrahend

def percentage(numerator: float, denominator: float) -> float:
    """Return (numerator / denominator) × 100 as a float."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing percentage.")
    return (numerator / denominator) * 100.0

# 5. A *distractor* analytical tool – not needed for the answer

def average_fair_value_of_noise_grants(before_year: int = 2012) -> float:
    """Return the average fair value of grants issued *before* `before_year` but
    *excluding* the July-1-2011 grant.  Intended as a red-herring metric that
    is *not* necessary for solving the target question.
    """
    rows = _execute_query(
        """
        SELECT fair_value_million FROM grants
        WHERE grant_date < ? AND NOT (grant_date = '2011-07-01')
        """,
        (f"{before_year}-01-01",),
    )
    if not rows:
        return 0.0
    values = [r[0] for r in rows]
    return sum(values) / len(values)
