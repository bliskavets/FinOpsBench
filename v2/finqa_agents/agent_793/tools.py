import sqlite3
from typing import List, Dict, Tuple, Optional

_DB_PATH = "synthetic_finance.db"  # Default path created by synthetic_db_generator.py


def _open_conn(db_path: str = _DB_PATH):
    """Internal helper to open a read-only SQLite connection."""
    # `uri=True` with mode=ro prevents accidental writes by the agent.
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, check_same_thread=False)


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def list_redemption_dates_for_series(series_name: str) -> List[str]:
    """Return all redemption dates (ISO format) available for a given preferred-stock series."""
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT redemption_date
            FROM redemptions
            WHERE security_series = ?
            ORDER BY redemption_date ASC;
            """,
            (series_name,),
        )
        dates = [row[0] for row in cur.fetchall()]
        return dates
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def get_redemption_shares(series_name: str, redemption_date: str) -> Optional[int]:
    """Return the number of shares redeemed for a given series on the specified date."""
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT shares
            FROM redemptions
            WHERE security_series = ? AND redemption_date = ?;
            """,
            (series_name, redemption_date),
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 3
# ---------------------------------------------------------------------------

def get_redemption_price_per_share(series_name: str, redemption_date: str) -> Optional[int]:
    """Return the redemption price per share (integer USD) for a given series on the specified date."""
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT price_per_share
            FROM redemptions
            WHERE security_series = ? AND redemption_date = ?;
            """,
            (series_name, redemption_date),
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 4 (utility)
# ---------------------------------------------------------------------------

def calculate_total_cash_cost(shares: int, price_per_share: int) -> int:
    """Return the total cash cost given number of shares and price per share."""
    return shares * price_per_share
