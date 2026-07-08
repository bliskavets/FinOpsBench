import os
import sqlite3
from typing import List

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper (internal)
# ---------------------------------------------------------------------------

def _get_connection():
    """Internal helper that returns a read-only sqlite3 connection to the finance DB."""
    # SQLite has no true read-only flag that works cross-platform without URI;
    # we open the DB normally but expose only SELECT queries in tools.
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Expected synthetic finance database at '{DB_PATH}' but it does not exist. "
            "Make sure to run synthetic_db_generator.py first."
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (exposed to the agent)
# ---------------------------------------------------------------------------

def list_available_investment_years() -> List[int]:
    """Return the list of fiscal years for which we have the carrying amount of
    minority cost-method equity investments in non-publicly traded securities.

    This can be used as the first step to discover what years are available
    before pulling a specific amount.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT year FROM equity_investments_non_public ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_equity_investment_amount(year: int) -> int:
    """Given a fiscal year (e.g., 2009), return the reported carrying amount (in
    thousands USD) of the company's minority cost-method equity investments in
    non-publicly traded securities for that year.

    Raises
    ------
    ValueError
        If the requested year is not present in the database.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_thousands FROM equity_investments_non_public WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"Year {year} not found in equity_investments_non_public table. "
            "Use list_available_investment_years() to see valid years."
        )
    return row[0]


def compute_difference(newer_amount: int, older_amount: int) -> int:
    """Return the net change between two carrying amounts.

    The calculation performed is: newer_amount − older_amount.  A negative
    result indicates a decrease from the older year to the newer year.
    """
    return newer_amount - older_amount
