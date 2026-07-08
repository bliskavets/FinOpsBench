import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection():
    """Utility helper to obtain a read-only connection to the SQLite DB."""
    # `uri=True` allows opening the DB in read-only mode via URI
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Main tools that an agent can call
# ---------------------------------------------------------------------------

def list_mfc_years() -> List[int]:
    """Return the list of fiscal years for which MFC financial information is available.

    The list is sorted in ascending order. Example return value: [2011, 2012, 2013].
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM mfc_financials ORDER BY year ASC;")
        years = [row[0] for row in cur.fetchall()]
    return years


def get_backlog_year_end(year: int) -> int:
    """Return the backlog at year-end (in millions USD) for the specified year.

    Args:
        year: Four-digit fiscal year, e.g. 2012.

    Returns:
        Integer backlog amount in millions USD. If the year is not present,
        the function raises a ValueError.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT backlog_year_end FROM mfc_financials WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year} not found in database.")
        return row[0]


def scale_backlog_reporting_units(value: int) -> int:
    """Convert the backlog figure from the database unit (millions USD) to the unit
    used in the management report.

    In the original report fragment, the final answer is expressed with an
    additional trailing zero compared to the millions-unit data stored in the
    table. To replicate that reporting convention we multiply the number by 10.

    Args:
        value: Backlog amount (or average backlog) in millions USD.

    Returns:
        The value scaled to match the presentation unit used in the report.
    """
    return value * 10
