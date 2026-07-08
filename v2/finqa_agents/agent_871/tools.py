import sqlite3
from datetime import datetime, timedelta
from typing import List, Optional

_DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

############################################################
# Helper – internal use                                       
############################################################

def _get_connection(db_path: str = _DB_PATH):
    """Return a fresh connection to the synthetic finance DB."""
    return sqlite3.connect(db_path)

############################################################
# Public tools (visible to the agent)                        
############################################################

def list_periods_in_quarter(quarter_end_date: str) -> List[str]:
    """Return a list of period_label strings for fiscal months that compose
    the quarter ending on *quarter_end_date* (inclusive).

    quarter_end_date should be provided in ISO format "YYYY-MM-DD" (e.g. "2016-12-31").
    The function looks backwards 92 days (≈ one quarter) to capture the three fiscal
    months that make up the quarter.  The labels are returned in chronological
    order (earliest first).
    """
    conn = _get_connection()
    cur = conn.cursor()

    # Determine an approximate lower-bound date 92 days prior to the quarter end
    end_dt = datetime.strptime(quarter_end_date, "%Y-%m-%d").date()
    start_bound = end_dt - timedelta(days=92)  # 92 days covers any 3-month period

    cur.execute(
        """
        SELECT period_label, period_start, period_end
        FROM   share_repurchases
        WHERE  period_end <= ? AND period_start >= ?
        ORDER  BY period_start ASC;
        """,
        (quarter_end_date, start_bound.isoformat()),
    )
    rows = cur.fetchall()
    conn.close()

    return [row[0] for row in rows]


def get_shares_purchased_for_period(period_label: str) -> Optional[int]:
    """Given a *period_label* (as returned by list_periods_in_quarter), return the
    integer number of shares that were repurchased during that fiscal month.
    If the label is not found, the function returns None.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT shares_purchased
        FROM   share_repurchases
        WHERE  period_label = ?;
        """,
        (period_label,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else int(row[0])


def average_integer(values: List[int]) -> Optional[int]:
    """Compute the floor division average of the supplied integers, mimicking the
    presentation style of the disclosure (whole-number shares).  If *values* is
    empty the function returns None.
    """
    if not values:
        return None
    return sum(values) // len(values)
