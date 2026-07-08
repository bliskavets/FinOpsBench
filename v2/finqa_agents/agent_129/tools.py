import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"  # The database is expected to be generated in CWD.


def _get_connection():
    """Internal helper to obtain a read-only SQLite connection."""
    # `uri=True` allows us to open in read-only mode (safer for agents).
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ------------------------------  PUBLIC TOOLS  ------------------------------ #


def list_q4_2013_sale_period_ids() -> List[int]:
    """
    Return a list of period identifiers (primary keys in the equity_sales table)
    that fall **entirely** inside the 4th quarter of 2013 (2013-10-01 .. 2013-12-31).

    The agent can subsequently retrieve detailed information about each period
    via `get_sale_detail(period_id)`.
    """
    q4_start = "2013-10-01"
    q4_end = "2013-12-31"

    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id
            FROM equity_sales
            WHERE period_start >= ? AND period_end <= ?
            ORDER BY period_start;
            """,
            (q4_start, q4_end),
        )
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()


def get_sale_detail(period_id: int) -> Tuple[int, float]:
    """
    Given a period identifier (as returned by `list_q4_2013_sale_period_ids`),
    return a tuple `(shares_sold, average_price)` for that specific record.

    * shares_sold     – integer number of shares sold in the period
    * average_price   – float, the average selling price per share in USD
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT shares_sold, average_price
            FROM equity_sales
            WHERE id = ?;
            """,
            (period_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No sale period found for id={period_id}")
        return int(row[0]), float(row[1])
    finally:
        conn.close()


__all__ = [
    "list_q4_2013_sale_period_ids",
    "get_sale_detail",
]