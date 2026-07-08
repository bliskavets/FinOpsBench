import sqlite3
from datetime import datetime
from typing import Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (internal use only – NOT exposed as tools in docstrings)
# ---------------------------------------------------------------------------

def _open_conn(path: str = DB_PATH):
    return sqlite3.connect(path)

# ---------------------------------------------------------------------------
# Public tools – these will be visible to the agent
# ---------------------------------------------------------------------------

def get_latest_dividend_id_before(date_iso: str) -> Optional[int]:
    """Return the id of the most recently announced dividend whose announcement_date
    is earlier than (or equal to) the supplied date (ISO-8601 yyyy-mm-dd).
    If no dividend exists before the date, returns None.
    """
    target = datetime.fromisoformat(date_iso)
    with _open_conn() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT id, announcement_date FROM dividends
            WHERE announcement_date <= ?
            ORDER BY announcement_date DESC
            LIMIT 1
            """,
            (date_iso,),
        )
        row = cur.fetchone()
        return row[0] if row else None

def get_dividend_per_share(dividend_id: int) -> float:
    """Given a dividend record id, return the per_share_amount for that dividend."""
    with _open_conn() as con:
        cur = con.cursor()
        cur.execute(
            "SELECT per_share_amount FROM dividends WHERE id = ?",
            (dividend_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Dividend id {dividend_id} not found")
        return float(row[0])

def get_holder_count_on_date(date_iso: str) -> int:
    """Return the number of holders of record that was reported exactly on the given
    ISO date. If there is no exact match, raise an error so the caller can react.
    """
    with _open_conn() as con:
        cur = con.cursor()
        cur.execute(
            "SELECT holder_count FROM holder_records WHERE reference_date = ?",
            (date_iso,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No holder count recorded for {date_iso}")
        return int(row[0])