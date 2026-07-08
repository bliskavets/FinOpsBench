import sqlite3
import os
from typing import List, Dict

"""
High-level helper functions ("tools") that agentic models can call while
solving the task.  These tools purposely expose only **abstracted** access to
information stored inside the SQLite database.  The agent does **not** get raw
SQL access; instead it must combine results from these helpers via reasoning.

Database file
-------------
Unless a custom path is provided, the tools look for the SQLite database at
``synthetic_finance.db`` in the current working directory—the same location
where the DB-generation script stores it.
"""

def _open_connection(db_path: str = "synthetic_finance.db") -> sqlite3.Connection:
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"Database file '{db_path}' not found. Run synthetic_db_generator.py first."
        )
    conn = sqlite3.connect(db_path)
    # Return rows as dictionaries to make JSON-serialisation easier for LLMs.
    conn.row_factory = sqlite3.Row
    return conn


def fetch_all_depreciation_changes(db_path: str = "synthetic_finance.db") -> List[Dict]:
    """Return **all** records describing year-over-year depreciation increases.

    Each element in the returned list is a dict with the keys:
        • year              – the year whose depreciation change is described
        • compare_to_year   – the base year used for the comparison
        • percent_increase  – integer percentage (7 means 7 %)

    The agent can inspect the full list, pick whichever records it needs and
    perform computations (such as adding percentages).
    """
    conn = _open_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT year, compare_to_year, percent_increase FROM depreciation_changes;")
    rows = cur.fetchall()
    conn.close()

    # Convert sqlite3.Row objects to plain dicts so they serialise nicely.
    return [dict(row) for row in rows]


def get_depreciation_increase(year: int, compare_to_year: int, db_path: str = "synthetic_finance.db") -> int:
    """Return the percentage increase in depreciation for *year* vs *compare_to_year*.

    Example: ``get_depreciation_increase(2014, 2013)`` → ``7``
    If the pair is not present in the database the function raises ``ValueError``.
    """
    conn = _open_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT percent_increase
        FROM depreciation_changes
        WHERE year = ? AND compare_to_year = ?;
        """,
        (year, compare_to_year),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(
            f"No depreciation change recorded for year {year} vs {compare_to_year}."
        )
    return row[0]
