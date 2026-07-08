import sqlite3
from pathlib import Path

DB_FILE = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection():
    """Internal helper returning an sqlite3 connection to the synthetic DB.

    The function assumes the database file is located in the same directory
    where the process is executed (or provide an absolute path by setting
    the DB_FILE constant accordingly).
    """
    db_path = Path(DB_FILE)
    if not db_path.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {db_path.resolve()}. Make sure to run the "
            "synthetic_db_generator script before using the tools."
        )
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_year_end_outstanding_shares(year: int) -> int:
    """Return the number of shares outstanding at 31-Dec of the specified year.

    Parameters
    ----------
    year : int
        The calendar year for which the 31-Dec outstanding share count
        should be retrieved.

    Returns
    -------
    int
        The number of shares outstanding (whole-share units).
    """
    query = "SELECT shares_outstanding FROM shares_summary WHERE year_end = ?"
    year_end_key = f"{year}-12-31"

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (year_end_key,))
        result = cur.fetchone()

    if result is None:
        raise ValueError(f"No outstanding-share information stored for year {year}.")

    return int(result[0])


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def calculate_percentage_increase(start_value: int, end_value: int) -> float:
    """Calculate the percentage increase from `start_value` to `end_value`.

    This is a convenience wrapper so an agent does not need to perform the
    arithmetic in the scratchpad but can instead call this tool after it has
    gathered the relevant numeric inputs (perhaps via other tools).

    The returned value is the raw percentage (e.g. 33.57 for a 33.57 % increase).
    """
    if start_value == 0:
        raise ValueError("start_value cannot be zero when calculating percentage increase.")
    return (end_value - start_value) / start_value * 100.0
