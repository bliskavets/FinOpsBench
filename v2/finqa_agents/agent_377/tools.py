import sqlite3
from pathlib import Path
from typing import List

# ---------------------------------------------------------------------------
# Low-level database helper (private)
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_conn():
    """Return a *read-only* SQLite connection to the synthetic finance DB."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file not found at {_DB_PATH}. Have you run the generator?"
        )
    # URI mode with immutable=1 makes the connection read-only which is safer
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Public tools that an agent can call
# ---------------------------------------------------------------------------

def list_years_with_intrinsic_values() -> List[int]:
    """Return a list of calendar years for which the database stores an
    *intrinsic value* disclosure related to incentive/performance unit &
    restricted share unit awards.  The years are sorted in descending order.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT year
        FROM award_intrinsic_values
        WHERE award_type = 'incentive_and_restricted_units'
        ORDER BY year DESC
        """
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_intrinsic_value_bln(year: int) -> float:
    """Given a *year* (e.g. 2016), return the intrinsic value in **billions of
    USD** for incentive/performance unit & restricted share unit awards that
    *vested* during that year.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT intrinsic_value_bln
        FROM award_intrinsic_values
        WHERE year = ? AND award_type = 'incentive_and_restricted_units'
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No intrinsic value recorded for year {year}.")
    return float(row[0])
