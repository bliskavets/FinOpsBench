import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location used by the db generator


def _get_connection():
    """Return a read-only connection to the synthetic finance database."""
    # SQLite URI for read-only mode; the file must exist.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tools to be exposed to the agent
# ---------------------------------------------------------------------------

def list_snapshot_dates() -> List[str]:
    """Return all report dates (as ISO strings YYYY-MM-DD) for which the
    company disclosed the outstanding non-vested incentive/performance unit
    shares.  The list is sorted in ascending chronological order.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT report_date FROM nonvested_incentive_performance_shares ORDER BY report_date ASC"
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_share_count_on(report_date: str) -> int:
    """Given a *report_date* in the format YYYY-MM-DD, return the amount of
    non-vested incentive/performance unit shares (in thousands) that were
    outstanding on that date.  If the date does not exist in the database,
    a ValueError is raised.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT share_count FROM nonvested_incentive_performance_shares WHERE report_date = ?",
            (report_date,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No record found for date {report_date}")
    return int(row[0])
