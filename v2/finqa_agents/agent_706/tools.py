import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

# ----------------------------- Helper utilities -----------------------------

def _fetch_single_value(query: str, params: Tuple) -> float:
    """Internal DB helper – fetches a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for the given parameters.")
        return float(row[0])
    finally:
        conn.close()

# ---------------------------------- TOOLS ----------------------------------

def get_total_amount_for_obligation(obligation_name: str) -> float:
    """
    Return the *total* contractual amount (in millions of USD) for a given
    obligation (e.g. "long-term debt").
    The function looks up the obligation in the synthetic database and extracts
    the value associated with the "total" timeframe bucket.
    """
    query = (
        """
        SELECT ob.amount_mn
        FROM obligations o
        JOIN obligation_breakdown ob ON ob.obligation_id = o.id
        WHERE lower(o.name) = lower(?) AND lower(ob.timeframe) = 'total'
        """
    )
    return _fetch_single_value(query, (obligation_name,))


def get_obligation_amount_for_timeframe(obligation_name: str, timeframe: str) -> float:
    """
    Return the contractual amount (in millions of USD) for a given obligation
    *restricted* to a specific timeframe bucket (e.g. "2013-2014").
    Example usage:
        get_obligation_amount_for_timeframe("long-term debt", "2013-2014")
    """
    query = (
        """
        SELECT ob.amount_mn
        FROM obligations o
        JOIN obligation_breakdown ob ON ob.obligation_id = o.id
        WHERE lower(o.name) = lower(?) AND lower(ob.timeframe) = lower(?)
        """
    )
    return _fetch_single_value(query, (obligation_name, timeframe))