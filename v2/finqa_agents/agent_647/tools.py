import sqlite3
from typing import List, Optional

# Path to the synthetic database that will be created by synthetic_db_generator.py
DB_PATH = "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Execute a SQL query that is expected to return a single numeric value.

    The helper exists to hide any direct SQL interaction details from the agent.
    Tools built on top of it expose clean Python call-signatures instead.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_obligation_amount(category: str, year: int) -> Optional[float]:
    """Return the amount (in millions of dollars) of a contractual obligation.

    Arguments:
        category – obligation type (case-insensitive, uses underscores instead of spaces)
        year     – calendar year when the payment is due

    Example:
        >>> get_obligation_amount("purchase_obligations", 2015)
        3266.0
    """
    query = """
        SELECT amount
        FROM obligations
        WHERE LOWER(category) = LOWER(?) AND year = ?
        LIMIT 1;
    """
    return _fetch_single_value(query, (category, year))


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_total_contractual_obligations(year: int) -> Optional[float]:
    """Return the *total* contractual obligations for a given year (in millions)."""
    return get_obligation_amount("total", year)


# ---------------------------------------------------------------------------
# TOOL 3 (auxiliary)
# ---------------------------------------------------------------------------

def list_available_obligation_categories(year: int) -> List[str]:
    """List all obligation categories that have a recorded amount for the given year."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT category
        FROM obligations
        WHERE year = ?
        ORDER BY category;
        """,
        (year,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]
