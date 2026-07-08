import sqlite3
from typing import Dict

DB_PATH = "synthetic_finance.db"  # every tool will use the same on-disk database


def _fetch_one(query: str, params=()):
    """Utility helper to run a SELECT that must return exactly one row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for given parameters")
        return row


# ---------------------------------------------------------------------------
#                               PUBLIC TOOLS
# ---------------------------------------------------------------------------

def get_backlog_breakdown_for_segment(year: int, segment: str) -> Dict[str, float]:
    """
    Returns the funded and unfunded backlog (in millions of dollars) for the
    specified business *segment* and *year*.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g. 2017).
    segment : str
        Name of the segment such as "Ingalls", "Newport News", etc.  The match
        is case-insensitive.

    Returns
    -------
    dict
        { "funded": float, "unfunded": float }

    Example usage
    -------------
    >>> get_backlog_breakdown_for_segment(2017, "Ingalls")
    {'funded': 5920.0, 'unfunded': 2071.0}
    """
    row = _fetch_one(
        """
        SELECT funded, unfunded
        FROM   backlog
        WHERE  year = ? AND lower(segment) = lower(?)
        """,
        (year, segment),
    )
    funded, unfunded = row
    return {"funded": funded, "unfunded": unfunded}


def get_companywide_backlog_breakdown(year: int) -> Dict[str, float]:
    """
    Returns the funded and unfunded backlog (in millions) for the entire company
    for the given *year*.

    The company-wide numbers are stored in the row whose segment is "total".
    """
    row = _fetch_one(
        """
        SELECT funded, unfunded
        FROM   backlog
        WHERE  year = ? AND lower(segment) = 'total'
        """,
        (year,),
    )
    funded, unfunded = row
    return {"funded": funded, "unfunded": unfunded}


def list_available_years() -> list:
    """Return a sorted list of fiscal years for which backlog data exist."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM backlog ORDER BY year;")
        return [row[0] for row in cur.fetchall()]
