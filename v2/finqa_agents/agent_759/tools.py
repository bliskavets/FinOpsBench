import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Helper (internal) – we keep it private so the agent cannot call raw SQL.
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH):
    """Return a read-only connection to the SQLite database."""
    # Using URI mode to open read-only – prevents accidental writes from tools.
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Public tools (exposed to the agent)
# ---------------------------------------------------------------------------

def get_swap_ids_by_interest_rate(interest_rate: str) -> List[int]:
    """
    Retrieve a list of swap_agreements ids that exactly match the provided
    interest_rate string (e.g. "3.95%", "4.08%" ).  Returns an empty list if
    nothing matches.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """SELECT id FROM swap_agreements WHERE interest_rate = ?""", (interest_rate,)
        )
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()


def get_notional_by_swap_id(swap_id: int) -> Optional[int]:
    """
    Given a swap id, return its notional_amount in dollars.  Returns None if the
    id does not exist.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT notional_amount FROM swap_agreements WHERE id = ?", (swap_id,)
        )
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def get_total_notional() -> int:
    """
    Return the sum of the notional_amount column across all swap agreements.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT SUM(notional_amount) FROM swap_agreements")
        total = cur.fetchone()[0]
        return 0 if total is None else int(total)
    finally:
        conn.close()