import os
import sqlite3
from typing import List

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def get_shares_issued_in_year(year: int) -> List[int]:
    """Return *individual* share-issuance amounts that happened during *year*.

    The function looks up the synthetic_finance.db SQLite database and
    retrieves the value stored in the *shares* column for every row in
    share_events whose event_type is "issuance" and whose event_date falls
    within the provided calendar *year*.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            """
            SELECT shares FROM share_events
            WHERE event_type = 'issuance'
              AND substr(event_date, 1, 4) = ?
            """,
            (str(year),),
        )
        rows = cur.fetchall()
        # Each row is a one-element tuple (shares,).  We convert to int list.
        return [int(r[0]) for r in rows]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def aggregate_shares(share_numbers: List[int]) -> int:
    """Utility that sums an iterable of *share_numbers* and returns the total."""
    return sum(share_numbers)
