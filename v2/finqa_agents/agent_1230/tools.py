import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # Default path where the DB generator stores the file

# -----------------------------------------------------------------------------
# Helper (internal – *not* exposed as a tool). It opens a short-lived read-only
# connection, executes the query and returns the fetched results. Keeping the
# DB interaction in one place makes the individual tools easy to read.
# -----------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()):  # pragma: no cover – tiny helper
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# -----------------------------------------------------------------------------
# TOOLS (these functions are what the agent will be allowed to call).
# -----------------------------------------------------------------------------

def list_credit_commitment_categories(as_of_date: str) -> List[str]:
    """
    Return a list with every commitment category that has at least one entry for
    the given date (date format: "YYYY-MM-DD").

    Example usage:
        >>> list_credit_commitment_categories("2010-12-31")
        ["commercial and similar letters of credit", ...]
    """
    rows = _fetchall(
        """
        SELECT DISTINCT category
        FROM credit_commitments
        WHERE as_of_date = ?
        ORDER BY category
        """,
        (as_of_date,),
    )
    return [r[0] for r in rows]


def get_commitment_amount_millions(as_of_date: str, category: str, region: str) -> int:
    """
    Return the amount (in USD millions) for a single commitment *category* at
    the specified date and *region* ("US" or "OutsideUS").  If the combination
    is not present, 0 is returned.
    """
    rows = _fetchall(
        """
        SELECT amount_millions
        FROM credit_commitments
        WHERE as_of_date = ? AND category = ? AND region = ?
        """,
        (as_of_date, category, region),
    )
    return rows[0][0] if rows else 0


# -----------------------------------------------------------------------------
# A small convenience tool that can help with debugging or exploration but is
# *not* strictly required to answer the target question.
# -----------------------------------------------------------------------------

def list_available_dates() -> List[str]:
    """Return all dates that exist in the credit_commitments table (asc)"""
    rows = _fetchall("SELECT DISTINCT as_of_date FROM credit_commitments ORDER BY as_of_date")
    return [r[0] for r in rows]
