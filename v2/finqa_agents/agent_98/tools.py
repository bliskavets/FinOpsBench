import sqlite3
from functools import lru_cache
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

@lru_cache(maxsize=1)
def _get_connection():
    """Internal helper that caches a single sqlite connection to the synthetic database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {DB_PATH.resolve()}. Make sure to run the DB generator first."
        )
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = lambda cur, row: row[0]  # return single column values directly
    return conn

# -----------------------------------------------------------------------------
#  Tools exposed to the agent
# -----------------------------------------------------------------------------

def get_obligation_categories():
    """Return a list of all obligation categories that appear in the schedule (e.g., term loan, operating leases, etc.)."""
    conn = _get_connection()
    cursor = conn.execute("SELECT category FROM obligations WHERE category <> 'total'")
    return cursor.fetchall()


def get_obligation_amount(category: str):
    """Return the monetary amount (in millions) associated with the given obligation category.

    Example usage:
        amount = get_obligation_amount("operating leases")
    """
    conn = _get_connection()
    cursor = conn.execute(
        "SELECT amount FROM obligations WHERE lower(category) = lower(?)", (category,)
    )
    result = cursor.fetchone()
    if result is None:
        raise ValueError(f"No obligation found for category '{category}'.")
    return result


def get_total_contractual_obligations():
    """Return the total contractual obligations amount (in millions) shown at the bottom of the schedule."""
    conn = _get_connection()
    cursor = conn.execute("SELECT amount FROM obligations WHERE category = 'total'")
    result = cursor.fetchone()
    if result is None:
        # Fallback: sum all individual obligations if the explicit 'total' row is missing
        cursor = conn.execute("SELECT SUM(amount) FROM obligations WHERE category <> 'total'")
        result = cursor.fetchone()
    return result
