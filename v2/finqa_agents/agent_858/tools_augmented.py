import sqlite3
from pathlib import Path
from typing import List, Optional

"""
A richer toolbox that sits on top of the *augmented* synthetic database built by
``synthetic_db_generator_augmented.py``.  The helpers intentionally expose the
database *dimensionality* (risk, year, impact-type) so that an autonomous agent
must orchestrate several calls – potentially in the right order – to retrieve
all the numbers required to answer the evaluation question.

Nothing gives the final answer in a single hop.

All monetary figures are expressed in **millions of U.S. dollars** and stored
in signed form (negative for adverse impacts, positive for beneficial ones).
"""

###############################################################################
# Database location
###############################################################################

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Internal DB utility
###############################################################################

def _query_single(sql: str, params: tuple) -> Optional[int]:
    """Run `sql` and return the first column of the first row or ``None``."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _query_many(sql: str, params: tuple = ()) -> List[tuple]:
    """Run `sql` and return all rows (as tuples)."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tools – individually simple, but must be piped together
###############################################################################

def get_risk_id(risk_name: str) -> Optional[int]:
    """Return the surrogate *risk_id* corresponding to a textual risk name."""
    sql = "SELECT risk_id FROM risks WHERE name = ?"
    return _query_single(sql, (risk_name,))


def list_all_risk_names() -> List[str]:
    """Return the list of *all* risk names present in the database (decoys included)."""
    sql = "SELECT name FROM risks ORDER BY name"
    rows = _query_many(sql)
    return [r[0] for r in rows]


def get_year_id(year: int) -> Optional[int]:
    """Return the surrogate *year_id* for a given calendar year."""
    sql = "SELECT year_id FROM years WHERE year = ?"
    return _query_single(sql, (year,))


def list_available_years() -> List[int]:
    """Return every distinct year for which data exists in the DB."""
    sql = "SELECT year FROM years ORDER BY year"
    rows = _query_many(sql)
    return [r[0] for r in rows]


def get_impact_type_id(label: str) -> Optional[int]:
    """Translate impact-type label ("adverse" / "positive") into its numeric id."""
    sql = "SELECT impact_type_id FROM impact_types WHERE label = ?"
    return _query_single(sql, (label,))


def get_impact_amount(risk_id: int, year_id: int, impact_type_id: int) -> Optional[int]:
    """Return the *signed* amount (in millions) for an (risk, year, type) triple."""
    sql = (
        "SELECT amount FROM impacts "
        "WHERE risk_id = ? AND year_id = ? AND impact_type_id = ?"
    )
    return _query_single(sql, (risk_id, year_id, impact_type_id))

###############################################################################
# A handful of *distractor* helpers (harmless but irrelevant)
###############################################################################

def list_top_positive_impacts(limit: int = 5) -> List[tuple]:
    """Return (risk_name, year, amount) tuples for the largest *positive* impacts.

    Purely a convenience function – *not* required for solving the target task.
    """
    sql = (
        """
        SELECT r.name, y.year, i.amount
        FROM impacts i
        JOIN risks r   USING(risk_id)
        JOIN years y   USING(year_id)
        JOIN impact_types t USING(impact_type_id)
        WHERE t.label = 'positive'
        ORDER BY i.amount DESC
        LIMIT ?
        """
    )
    return _query_many(sql, (limit,))


__all__ = [
    # Core primitives
    "get_risk_id",
    "list_all_risk_names",
    "get_year_id",
    "list_available_years",
    "get_impact_type_id",
    "get_impact_amount",
    # Decoys
    "list_top_positive_impacts",
]
