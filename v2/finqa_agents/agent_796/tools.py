import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # the database is created by synthetic_db_generator.py


def _connect():
    """Helper: create a read-only connection to the SQLite database."""
    # `uri=True` lets us open the file in read-only mode. If the file does not
    # exist the agent will naturally fail, which is acceptable.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#                              TOOL DEFINITIONS
# ---------------------------------------------------------------------------

def list_repurchase_periods(year: int) -> List[str]:
    """
    Return the textual identifiers (e.g. "October 1-31 2016") for all share
    repurchase periods that belong to the supplied calendar year.
    The periods are sorted in the order they were recorded in the database.

    Parameters
    ----------
    year : int
        The calendar year of interest (e.g. 2016).

    Returns
    -------
    List[str]
        A list of period strings.
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT period
            FROM share_repurchases
            WHERE period LIKE ?
            ORDER BY id ASC;
            """,
            (f"%{year}",),
        )
        return [row[0] for row in cur.fetchall()]


def get_repurchase_stats(period: str) -> Tuple[int, float]:
    """
    For a single repurchase period, return a tuple containing:
      1. The number of shares purchased (as an integer).
      2. The average price paid per share during that period (as a float).

    Parameters
    ----------
    period : str
        The textual identifier of the period exactly as returned by
        `list_repurchase_periods` (case-sensitive match).

    Returns
    -------
    Tuple[int, float]
        (shares_purchased, average_price_paid)
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT shares_purchased, average_price
            FROM share_repurchases
            WHERE period = ?
            LIMIT 1;
            """,
            (period,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No repurchase data found for period: {period}")
        return int(row[0]), float(row[1])
