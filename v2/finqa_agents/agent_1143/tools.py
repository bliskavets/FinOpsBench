import sqlite3
from typing import List

# -----------------------------------------------------------------------------
# tools.py
# -----------------------------------------------------------------------------
# A minimal set of abstraction functions ("tools") that an agent can invoke to
# eventually answer the question:
#   "What was the change in billions in remarketing programs between
#    December 31, 2013 and December 31, 2012?"
#
# The agent is NOT allowed to execute arbitrary SQL.  These helpers expose only
# a whitelisted set of read-only queries and lightweight calculations.
# -----------------------------------------------------------------------------

_DB_FILE = "synthetic_finance.db"  # default location created by the generator


def get_remarketing_amount(year: int, db_path: str = _DB_FILE) -> float:
    """Return the dollar amount (in billions) that supported remarketing programs
    on December 31 of the specified year.

    Parameters
    ----------
    year : int
        Four-digit year (e.g. 2013).
    db_path : str, optional
        Path to the SQLite database file.  Defaults to the canonical
        `synthetic_finance.db` produced by `synthetic_db_generator.py`.

    Returns
    -------
    float
        The amount in billions of dollars.
    """
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_billion FROM remarketing_programs WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No remarketing-program record found for year {year}.")
        return float(row[0])


def list_years(db_path: str = _DB_FILE) -> List[int]:
    """Return a list of the years for which we have remarketing-program data."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM remarketing_programs ORDER BY year;")
        return [int(r[0]) for r in cur.fetchall()]


def compute_absolute_difference(value_a: float, value_b: float) -> float:
    """Compute the absolute difference between two numeric values.

    This utility performs no database access; it simply returns
    `abs(value_a - value_b)`.
    """
    return abs(value_a - value_b)


__all__ = [
    "get_remarketing_amount",
    "list_years",
    "compute_absolute_difference",
]