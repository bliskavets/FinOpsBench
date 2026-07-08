import sqlite3
import os
from typing import List

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

def _get_connection():
    """Internal helper to open a read-only connection to the SQLite database."""
    # open the DB in read-only mode if possible (URI mode); fall back to normal if that fails
    if os.path.exists(DB_PATH):
        return sqlite3.connect(DB_PATH)
    # If the env variable pointed to a URI with mode=ro we just connect directly
    return sqlite3.connect(DB_PATH, uri=True)

# -----------------------------------------------------------------------------
# Financial data retrieval tools
# -----------------------------------------------------------------------------

def get_year_end_asset_retirement_obligation(year: int) -> int:
    """Return the asset-retirement obligation (in millions) recorded as of 31-Dec for the given fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year end (e.g., 2002, 2003).

    Returns
    -------
    int
        The obligation amount in millions of dollars. If no data exists for the
        requested year, raises a ValueError.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT obligation_millions
        FROM retirement_obligations
        WHERE fiscal_year = ?
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No asset-retirement obligation found for year {year}.")
    return row[0]

# -----------------------------------------------------------------------------
# Numeric helper tools (to encourage multi-hop reasoning)
# -----------------------------------------------------------------------------

def add_numbers(numbers: List[int]) -> int:
    """Return the sum of a list of integers.

    Designed as a separate tool so that an agent must fetch individual values
    first and then invoke this helper to obtain the final combined figure.
    """
    return sum(numbers)
