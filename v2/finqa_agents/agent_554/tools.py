import sqlite3
from typing import Optional, Dict

DB_PATH = "synthetic_finance.db"  # Default path – test harness may override via env var

############################################################
# Low-level DB helper ( NOT exposed as a tool )
############################################################

def _get_connection(db_path: str = DB_PATH):
    """Return a read-only sqlite3 connection to the synthetic finance DB."""
    conn = sqlite3.connect(db_path)
    # Return rows as dict-like objects for convenience
    conn.row_factory = sqlite3.Row
    return conn

############################################################
# Public tools – These are the ONLY callables the agent sees
############################################################

def lookup_dividend_id(company: str, declaration_date: str) -> Optional[int]:
    """
    Given a company name and a declaration date (ISO format YYYY-MM-DD),
    return the primary key (id) of the corresponding dividend record if it
    exists, otherwise return None.

    Example usage:
        id_ = lookup_dividend_id("Humana", "2018-11-02")
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT id FROM Dividends
            WHERE company = ? AND declaration_date = ?
            """,
            (company, declaration_date),
        )
        row = cur.fetchone()
        return row["id"] if row else None
    finally:
        conn.close()


def get_dividend_per_share(dividend_id: int) -> Optional[float]:
    """
    Retrieve the per-share dividend amount (in USD) for a given dividend
    record identified by its id. Returns None if the id is not found.
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT per_share_amount_usd FROM Dividends WHERE id = ?", (dividend_id,)
        )
        row = cur.fetchone()
        return row["per_share_amount_usd"] if row else None
    finally:
        conn.close()


def get_dividend_aggregate_amount(dividend_id: int) -> Optional[float]:
    """
    Retrieve the aggregate dividend amount in millions of USD for the given
    dividend record id. Returns None if the id is not found.
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT aggregate_amount_millions FROM Dividends WHERE id = ?", (dividend_id,)
        )
        row = cur.fetchone()
        return row["aggregate_amount_millions"] if row else None
    finally:
        conn.close()