import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path("synthetic_finance.db")

# Helpers --------------------------------------------------------------------

def _open_conn() -> sqlite3.Connection:
    """Open a read-only connection to the synthetic_finance.db file."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Expected synthetic_finance.db to exist. Run synthetic_db_generator.py first."
        )
    return sqlite3.connect(str(DB_PATH))

# Tools ----------------------------------------------------------------------

def get_partner_collaboration_revenue(partner: str, year: int) -> Optional[float]:
    """Return the collaboration revenue (in millions USD) for a given partner and year.

    Parameters
    ----------
    partner : str
        The name of the collaboration partner, e.g. "bayer healthcare".
    year : int
        The fiscal year of interest.

    Returns
    -------
    float | None
        Revenue amount in millions USD if found, otherwise None.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
            FROM collaboration_revenue
            WHERE LOWER(partner) = LOWER(?) AND year = ?;
            """,
            (partner, year),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def get_company_total_revenue(year: int) -> Optional[float]:
    """Return the company's total revenue (in millions USD) for the specified year.

    Parameters
    ----------
    year : int
        The fiscal year to query.

    Returns
    -------
    float | None
        Total revenue in millions USD if available, otherwise None.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_millions FROM total_revenue WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()