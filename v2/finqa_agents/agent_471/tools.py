import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper to get a connection. Each tool opens and closes its own connection to
# avoid sharing state between successive tool invocations.
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Tools intended for the agent to use
# ---------------------------------------------------------------------------

def list_derivative_categories(year: int) -> List[str]:
    """Return a list of derivative categories that have data for the given year.

    Parameters
    ----------
    year : int
        Reporting year (e.g., 2013).

    Returns
    -------
    List[str]
        All distinct categories for which beginning/ending balances are stored
        for the specified year.  Useful for an agent to discover the available
        categories before requesting specific balances.
    """
    conn = _get_conn()
    try:
        cur = conn.execute(
            """
            SELECT DISTINCT category
            FROM derivative_balances
            WHERE year = ?
            ORDER BY category
            """,
            (year,),
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()

def get_beginning_balance(category: str, year: int) -> float:
    """Fetch the beginning-of-year balance (in millions) for the given category.

    The value corresponds to the Level 3 derivative asset/(liability) balance at
    the start of the specified year.  Negative numbers denote net liabilities.
    """
    conn = _get_conn()
    try:
        cur = conn.execute(
            """
            SELECT beginning_balance_mil
            FROM derivative_balances
            WHERE category = ? AND year = ?
            """,
            (category, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No beginning balance found for category '{category}' in {year}.")
        return float(row[0])
    finally:
        conn.close()

def get_ending_balance(category: str, year: int) -> float:
    """Fetch the end-of-year balance (in millions) for the given category.

    The value corresponds to the Level 3 derivative asset/(liability) balance at
    the end of the specified year.  Negative numbers denote net liabilities.
    """
    conn = _get_conn()
    try:
        cur = conn.execute(
            """
            SELECT ending_balance_mil
            FROM derivative_balances
            WHERE category = ? AND year = ?
            """,
            (category, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No ending balance found for category '{category}' in {year}.")
        return float(row[0])
    finally:
        conn.close()