import sqlite3
from typing import Tuple

# -----------------------------------------------------------------------------
# tools.py
# -----------------------------------------------------------------------------
# A minimal set of high-level helper functions ("tools") that an autonomous
# agent can invoke in order to solve the question about the allowance for
# doubtful accounts.  The agent is NOT granted raw SQL access; instead it must
# work through these abstractions.
# -----------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # default path expected by the evaluation harness


def _get_connection():
    """Return a sqlite3 connection to the synthetic DB (read-only)."""
    # The DB is small; we can keep the connection simple.
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


# -----------------------------------------------------------------------------
# Finance-specific helper tools
# -----------------------------------------------------------------------------

def get_beginning_allowance_balance(year: int) -> float:
    """Return the beginning-of-year allowance for doubtful accounts balance.

    Parameters
    ----------
    year : int
        The fiscal year whose beginning balance is requested (e.g., 2016).

    Returns
    -------
    float
        The balance amount (in millions of USD) recorded at the start of the
        provided year.
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT balance_beginning
            FROM allowance_doubtful_accounts
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year} not found in allowance table.")
        return float(row["balance_beginning"])
    finally:
        conn.close()


def calculate_percent_change(previous_balance: float, current_balance: float) -> float:
    """Compute the percent change between two balances.

    The result is: (current_balance - previous_balance) / previous_balance * 100

    A negative value indicates a decline.
    """
    if previous_balance == 0:
        raise ZeroDivisionError("Previous balance is zero; cannot compute percent change.")
    return (current_balance - previous_balance) / previous_balance * 100.0
