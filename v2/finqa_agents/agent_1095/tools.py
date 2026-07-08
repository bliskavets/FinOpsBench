import sqlite3
from typing import Dict, List, Tuple

DB_PATH = "synthetic_finance.db"  # default location created by the synthetic_db_generator


def _connect():
    """Internal helper to get a connection to the SQLite file."""
    return sqlite3.connect(DB_PATH)


def list_years_available() -> List[int]:
    """Return a list of years for which we have any performance-share-unit data.

    This is a convenience / enumeration utility and is **not** directly required
    to compute the final answer, but an agent may want to explore which years
    are present before drilling down further.
    """
    con = _connect()
    cur = con.cursor()
    cur.execute("""SELECT DISTINCT year FROM performance_share_unit_awards ORDER BY year;""")
    years = [row[0] for row in cur.fetchall()]
    con.close()
    return years


def list_award_shares_by_status(year: int) -> Dict[str, int]:
    """Return a mapping {status -> shares} for the specified *year*.

    Example output for 2015 might look like: {"Granted": 10705, "Vested": 0, ...}
    """
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT status, shares
        FROM performance_share_unit_awards
        WHERE year = ?;
        """,
        (year,),
    )
    mapping: Dict[str, int] = {}
    for status, shares in cur.fetchall():
        mapping[status] = shares
    con.close()
    return mapping


def get_award_fair_value(year: int, status: str) -> float:
    """Return the grant-date fair value per share (USD) for the specified year & status.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2015).
    status : str
        Award status, e.g. "Granted", "Vested".
    """
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT fair_value_per_share
        FROM performance_share_unit_awards
        WHERE year = ? AND LOWER(status) = LOWER(?);
        """,
        (year, status),
    )
    row = cur.fetchone()
    con.close()
    if row is None:
        raise ValueError(f"No record found for {status} in {year}.")
    return float(row[0])


def calculate_dollar_value(shares: int, fair_value_per_share: float) -> float:
    """Simple arithmetic helper that multiplies *shares* by *fair_value_per_share* (USD)."""
    return shares * fair_value_per_share
