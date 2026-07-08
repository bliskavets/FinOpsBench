import os
import sqlite3
from typing import Optional

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection(db_path: Optional[str] = None):
    """Internal helper to obtain a read-only connection to the SQLite database."""
    path = db_path or DB_PATH
    # open in read-only mode to protect the DB
    uri = f"file:{path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Primary tools that will be genuinely useful for answering the question
# ---------------------------------------------------------------------------

def get_basic_average_shares(year: int) -> float:
    """
    Return the weighted average shares outstanding for basic earnings per share
    for the specified fiscal year.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT basic FROM share_stats WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year} not found in database")
        return row[0]


def get_diluted_average_shares(year: int) -> float:
    """
    Return the weighted average shares outstanding for diluted earnings per share
    for the specified fiscal year.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT diluted FROM share_stats WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year} not found in database")
        return row[0]


# ---------------------------------------------------------------------------
# Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

def get_effect_of_dilutive_awards(year: int) -> float:
    """
    Return the incremental effect of dilutive stock options and other equity awards
    (in millions of shares) for the requested year.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT dilutive_effect FROM share_stats WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year} not found in database")
        return row[0]
