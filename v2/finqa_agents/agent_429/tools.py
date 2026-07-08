import sqlite3
from pathlib import Path
from functools import lru_cache

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

@lru_cache(maxsize=None)
def _get_connection():
    """Return a cached connection to the SQLite database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected synthetic database at {DB_PATH}. Run synthetic_db_generator.py first."
        )
    # Using isolation_level=None makes connection autocommit – fine for read-only usage.
    return sqlite3.connect(str(DB_PATH), isolation_level=None)


def get_cumulative_return(entity: str, year: int) -> float:
    """
    Fetch the cumulative total return for a given entity and fiscal year.

    Parameters
    ----------
    entity : str
        The name of the reporting entity (e.g. "peer group", "jkhy", "s&p 500").
    year : int
        The fiscal year of interest (e.g. 2011).

    Returns
    -------
    float
        The indexed cumulative return value (base year = 2010 => 100.0).
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM cumulative_returns
        WHERE entity = ? AND year = ?
        """,
        (entity.lower(), year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No return value found for entity '{entity}' in year {year}.")
    return float(row[0])


def compute_percentage_change(start_value: float, end_value: float) -> float:
    """
    Compute the percentage change from `start_value` to `end_value`, rounded to
    one decimal place.

    Returns
    -------
    float
        Percentage change (e.g. 8.3 for an 8.3% increase).
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero when computing percentage change.")
    pct = (end_value - start_value) / start_value * 100.0
    # Round to a single decimal as used in the disclosure.
    return round(pct, 1)
