import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""
A richer set of tools that interact with the *augmented* synthetic finance
SQLite database produced by `synthetic_db_generator_augmented.py`.

Design goals
------------
1.  Split the information required for the final answer across multiple
    granular tools so that an agent must chain several of them together.
2.  Add several *distractor* utilities that surface data irrelevant to the
    question, thereby increasing the search space for naïve agents.
3.  All database access is encapsulated—direct SQL queries by an agent are
    not possible.
"""

# ---------------------------------------------------------------------------
#   Internal helpers
# ---------------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Obtain a read-only connection to the augmented synthetic DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' was not found. Have you run "
            "synthetic_db_generator_augmented.py?"
        )
    # `check_same_thread=False` lets tools be invoked from threaded agents.
    return sqlite3.connect(DB_PATH, check_same_thread=False)


# ---------------------------------------------------------------------------
#   Core tools – essential for solving the purchase-commitments task
# ---------------------------------------------------------------------------

def list_commitment_years() -> List[str]:
    """Return a list of all fiscal years that have commitment breakdown data."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT year FROM commitments_breakdown")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def fetch_commitment_breakdown(year: str) -> List[Tuple[str, float]]:
    """Retrieve the commitments *components* for a given fiscal year.

    Parameters
    ----------
    year : str
        The fiscal year of interest (e.g. "2016").

    Returns
    -------
    List[Tuple[str, float]]
        A list of (component, amount) tuples such as [("fiber", 47.65), ...].
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT component, amount FROM commitments_breakdown WHERE year = ? ORDER BY component",
        (year,),
    )
    rows = cur.fetchall()
    conn.close()
    if not rows:
        raise ValueError(f"No commitment data found for year '{year}'.")
    return [(str(comp), float(amt)) for comp, amt in rows]


def fetch_commitment_summary(category: str) -> float:
    """Return the *summary* amount for a high-level category (e.g. "total")."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount FROM commitments_summary WHERE category = ? COLLATE NOCASE",
        (category,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Summary category '{category}' not recognised.")
    return float(row[0])


# ---------------------------------------------------------------------------
#   Supplementary / decoy tools – *not* needed for the correct answer
# ---------------------------------------------------------------------------

def fetch_operating_expense(year: int) -> float:
    """Return the operating expense for a given fiscal year (decoy data)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount FROM operating_expenses WHERE fiscal_year = ?", (year,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No operating expense data for {year}.")
    return float(row[0])


def list_operating_expense_years() -> List[int]:
    """List all years for which operating expense data is available (decoy)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT fiscal_year FROM operating_expenses ORDER BY fiscal_year")
    years = [int(row[0]) for row in cur.fetchall()]
    conn.close()
    return years
