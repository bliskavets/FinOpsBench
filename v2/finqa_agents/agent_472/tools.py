import os
import sqlite3

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper – internal use only
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str):
    """Internal helper to fetch a single integer value from the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query)
    value = cur.fetchone()[0]
    conn.close()
    return value

# ---------------------------------------------------------------------------
# Public tools (these are exposed to the agent)
# ---------------------------------------------------------------------------

def get_total_owned_facilities_count():
    """
    Returns the overall number of facilities that the company owns across all segments.
    """
    query = """
        SELECT SUM(owned) FROM facilities WHERE segment <> 'total';
    """
    return _fetch_single_value(query)


def get_total_facilities_count():
    """
    Returns the overall number of facilities (owned + leased) that the company operates across all segments.
    """
    query = """
        SELECT SUM(total) FROM facilities WHERE segment <> 'total';
    """
    return _fetch_single_value(query)
