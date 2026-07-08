import sqlite3
from typing import List

"""
A small collection of high-level helper functions ("tools") that abstract away the
SQL layer of the synthetic_finance.db database.  These are the **only** entry
points an agent will be allowed to call in order to retrieve the data that is
needed to answer the target question.

The database itself is created by synthetic_db_generator.py and contains a
single table called `dividends`.  The columns that matter are:
    id             INTEGER PRIMARY KEY
    record_date    DATE  (ISO-8601: YYYY-MM-DD)
    per_share      REAL  (USD per share)
    aggregate_mln  REAL  (total cash amount in millions USD)

The tools below have intentionally been designed so that an agent cannot obtain
all the required numbers with a single call.  A typical solution path is:
    1) Call `list_dividend_ids_by_record_date` to locate the relevant dividend
       record (there *could* be more than one returned).
    2) Pick the appropriate `dividend_id` and call
       `get_dividend_per_share(dividend_id)`.
    3) Call `get_dividend_aggregate_millions(dividend_id)` to obtain the second
       figure.
    4) Do the division externally.

This forces a multi-hop tool-calling strategy that is straightforward but not
trivial.
"""

DB_PATH = "synthetic_finance.db"


def _open_conn():
    """Open a read-only SQLite connection to the synthetic DB."""
    # URI mode with query string `mode=ro` prevents writes from the agent side.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#   Public tool functions
# ---------------------------------------------------------------------------

def list_dividend_ids_by_record_date(record_date: str) -> List[int]:
    """Return all dividend primary-key IDs whose *record_date* matches the
    supplied date string (expected format: YYYY-MM-DD).

    Example:
        >>> list_dividend_ids_by_record_date("2015-12-30")
        [2]
    """
    with _open_conn() as conn:
        cursor = conn.execute(
            """
            SELECT id
            FROM   dividends
            WHERE  record_date = ?
            ORDER BY id
            """,
            (record_date,),
        )
        rows = cursor.fetchall()
        return [row[0] for row in rows]


def get_dividend_per_share(dividend_id: int) -> float:
    """Return the cash amount per share (USD) for the specified *dividend_id*."""
    with _open_conn() as conn:
        cursor = conn.execute(
            """
            SELECT per_share
            FROM   dividends
            WHERE  id = ?
            """,
            (dividend_id,),
        )
        row = cursor.fetchone()
        if row is None:
            raise ValueError(f"Dividend ID {dividend_id} not found")
        return float(row[0])


def get_dividend_aggregate_millions(dividend_id: int) -> float:
    """Return the aggregate cash amount (in millions USD) for the
    specified *dividend_id*."""
    with _open_conn() as conn:
        cursor = conn.execute(
            """
            SELECT aggregate_mln
            FROM   dividends
            WHERE  id = ?
            """,
            (dividend_id,),
        )
        row = cursor.fetchone()
        if row is None:
            raise ValueError(f"Dividend ID {dividend_id} not found")
        return float(row[0])
