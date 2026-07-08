import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # The URI trick below opens the database in *read-only* mode so that tools
    # cannot accidentally modify it.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def list_aoci_report_dates() -> List[str]:
    """Return a chronologically-sorted list of all dates for which an AOCI total
    balance is available.  Dates are returned as ISO strings (YYYY-MM-DD).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT report_date FROM aoci_totals ORDER BY report_date ASC;"
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_aoci_total(report_date: str) -> int:
    """Return the accumulated other comprehensive income (AOCI) *total* balance
    (in millions of USD) for the given report date provided as an ISO string
    (YYYY-MM-DD).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total FROM aoci_totals WHERE report_date = ?;",
            (report_date,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No AOCI total found for the report date {report_date}. Available dates: {list_aoci_report_dates()}"
            )
    return row[0]
