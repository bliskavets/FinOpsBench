import sqlite3
from pathlib import Path
from typing import List, Optional

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

def _get_connection(db_path: Optional[Path] = None):
    """Internal helper that opens a read-only connection to the SQLite DB."""
    path = db_path or DB_PATH
    # SQLite URI for read-only access.  Works even if the DB is on a read-write FS
    uri = f"file:{path.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Public tools that an agent can call
# ---------------------------------------------------------------------------

def get_available_periods() -> List[str]:
    """Return a list of period labels available for 4Q16 share-repurchase data.
    Example result:
        ["oct. 1 through oct. 31", "nov. 1 through nov. 30", "dec. 1 through dec. 31", "total"]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT period FROM share_repurchases_q4_2016 ORDER BY rowid;")
        return [row[0] for row in cur.fetchall()]


def get_shares_purchased_for_month(month_abbr: str) -> int:
    """Return the exact number of shares repurchased during the specified month in 4Q16.

    Parameters
    ----------
    month_abbr : str
        Three-letter month abbreviation such as "Oct", "Nov", or "Dec" (case-insensitive).

    Returns
    -------
    int
        Number of shares purchased in that month.
    """
    month_abbr = month_abbr.strip().lower()
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT shares_purchased
            FROM share_repurchases_q4_2016
            WHERE lower(period) LIKE ?
            """,
            (f"{month_abbr}%",),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for month abbreviation '{month_abbr}'.")
        return row[0]


def get_total_shares_purchased_q4_2016() -> int:
    """Return the total number of shares purchased during the 4th quarter of 2016."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT shares_purchased
            FROM share_repurchases_q4_2016
            WHERE lower(period) = 'total'
            """
        )
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("Total row is missing from the database.")
        return row[0]


def calculate_percentage(part: int, whole: int, rounded: bool = True) -> str:
    """Return *part* expressed as a percentage of *whole*.

    If *rounded* is True (default), the result is rounded to the nearest whole
    percent and returned as a string with a "%" sign (e.g., "34%").  If
    *rounded* is False, the exact percentage (with two decimal places) is
    returned as a string (e.g., "33.99%").
    """
    if whole == 0:
        raise ValueError("'whole' must not be zero.")
    pct = part / whole * 100
    if rounded:
        return f"{round(pct)}%"
    return f"{pct:.2f}%"