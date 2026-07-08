import sqlite3
from pathlib import Path
from typing import Optional

"""
Tools for interacting with the synthetic finance database.
Each function is a *tool* that an agent can call to retrieve a specific
piece of information needed to answer the question.

The database file is assumed to be located in the same directory as this
module and named ``synthetic_finance.db`` (the default output of
``synthetic_db_generator.py``).
"""

# Locate the database next to this file
_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _open_conn() -> sqlite3.Connection:
    """Internal helper to open a read-only SQLite connection."""
    # The URI trick makes the connection read-only (prevents accidental writes)
    uri_path = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)


def get_proceeds_new_securitizations(year: int) -> Optional[float]:
    """Return the amount (in billions) of proceeds from new securitizations for the given year.

    Parameters
    ----------
    year : int
        Calendar year to query (e.g. 2008).

    Returns
    -------
    Optional[float]
        The proceeds amount in billions, or ``None`` if the year is not found.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT proceeds_new_securitizations_billion
            FROM municipal_bond_securitizations
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
    return None if row is None else row[0]


__all__ = [
    "get_proceeds_new_securitizations",
]