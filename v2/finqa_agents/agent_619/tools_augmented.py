import sqlite3
from pathlib import Path
from functools import lru_cache
from typing import List, Dict, Any, Optional, Tuple

"""
AUGMENTED TOOLKIT
=================
These tools sit on top of the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.  They purposefully expose only small,
carefully-curated slices of the underlying schema so that an agent must combine
multiple calls (multi-hop reasoning) to arrive at answers.

The *direct* SQL schema is hidden – the agent must go through these helpers.
"""

# ---------------------------
# 1. Connection management
# ---------------------------
_DB_PATH = Path(__file__).with_suffix(".db")  # => synthetic_finance.db in same dir


@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached read-only SQLite connection to the synthetic DB."""
    uri = f"file:{_DB_PATH.as_posix()}?immutable=1"
    return sqlite3.connect(uri, uri=True)


# -------------------------------------------------------------
# 2. Executive-level lookup – map human name  ➜  executive_id
# -------------------------------------------------------------

def find_executive_id_by_name(executive_name: str) -> Optional[int]:
    """Return the *executive_id* that matches *executive_name* (case-insensitive).

    Parameters
    ----------
    executive_name : str
        Name as it would appear in a report (punctuation/spacing tolerant – we
        normalise simple whitespace & case only).

    Returns
    -------
    int | None
        The primary-key ID or *None* if no approximate match was found.
    """
    name_norm = " ".join(executive_name.lower().split())  # collapse whitespace

    con = _get_connection()
    cur = con.execute("SELECT executive_id, name FROM executives")
    for exec_id, stored_name in cur.fetchall():
        stored_norm = " ".join(stored_name.lower().split())
        if stored_norm == name_norm:
            return exec_id
    return None


# ------------------------------------------------------------------
# 3. Option-grant inspection for a particular executive & year
# ------------------------------------------------------------------

def get_option_grant_details(executive_id: int, grant_year: int) -> Optional[Dict[str, Any]]:
    """Retrieve a *single* option-grant row for the given executive & year.

    If multiple grants exist for that year we merge them into one record whose
    `option_count` is the sum of the individual grants.
    """
    con = _get_connection()
    cur = con.execute(
        """
        SELECT option_count, vested, plan_id, grant_date
        FROM option_grants
        WHERE executive_id = ? AND grant_year = ?
        """,
        (executive_id, grant_year),
    )
    rows = cur.fetchall()
    if not rows:
        return None

    total_opts = sum(r[0] for r in rows)
    # just return metadata from the *first* row (sufficient for most analyses)
    option_count, vested, plan_id, grant_date = rows[0]
    return {
        "executive_id": executive_id,
        "grant_year": grant_year,
        "option_count": total_opts,
        "plan_id": plan_id,
        "vested": bool(vested),
        "first_grant_date": grant_date,
    }


# ------------------------------------------------------------
# 4. Exercise-price data  (one price per calendar year)
# ------------------------------------------------------------

def get_exercise_price_for_year(year: int) -> float:
    """Return the official exercise price for stock-option grants of *year*."""
    con = _get_connection()
    cur = con.execute(
        "SELECT exercise_price FROM pricing_history WHERE year = ?",
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No exercise-price data for year {year}")
    return float(row[0])


# ------------------------------------------------------------
# 5. Convenience maths helpers (no DB access)
# ------------------------------------------------------------

def compute_dollar_value(option_count: int, exercise_price: float) -> float:
    """Return raw dollar value (option_count × exercise_price)."""
    return option_count * exercise_price


def convert_to_millions(dollar_amount: float, precision: int = 1) -> float:
    """Convert *dollar_amount* to millions (rounded)."""
    return round(dollar_amount / 1_000_000, precision)


# --------------------------------------------------------------------
# 6. Distractor tools – useful in other analyses but *not* necessary to
#    solve the specific evaluation question.  They provide extra surface
#    area so an agent has to choose wisely.
# --------------------------------------------------------------------

def list_equity_plans() -> List[Tuple[int, str]]:
    """Return all (plan_id, plan_name) tuples defined in the DB."""
    con = _get_connection()
    return con.execute("SELECT plan_id, plan_name FROM equity_plans ORDER BY plan_id").fetchall()


def get_total_other_compensation(executive_id: int, year: int) -> float:
    """Aggregate *other* (non-equity) compensation for an exec in *year*.

    Purely a distractor for the main task.
    """
    con = _get_connection()
    cur = con.execute(
        "SELECT SUM(amount) FROM other_compensation WHERE executive_id = ? AND year = ?",
        (executive_id, year),
    )
    row = cur.fetchone()
    return float(row[0] or 0.0)


# ------------------
# Exportable symbol list
# ------------------
__all__ = [
    # Core path-to-answer helpers
    "find_executive_id_by_name",
    "get_option_grant_details",
    "get_exercise_price_for_year",
    "compute_dollar_value",
    "convert_to_millions",
    # Extras / distractors
    "list_equity_plans",
    "get_total_other_compensation",
]