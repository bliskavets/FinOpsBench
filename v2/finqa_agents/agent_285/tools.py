import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default name used by the db generator


def _get_connection():
    """Utility helper that returns a sqlite3 connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)


def list_available_money_pool_years() -> List[int]:
    """Return a list of fiscal years for which money-pool receivable balances are stored.

    This is useful as a discovery step before fetching individual balances.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM money_pool_receivables ORDER BY year")
        return [row[0] for row in cur.fetchall()]


def get_money_pool_receivable_amount(year: int) -> int:
    """Return the money-pool receivable balance (in thousands) for a specific fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year for which to retrieve the balance.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_thousands FROM money_pool_receivables WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No money-pool receivable data for year {year}.")
        return row[0]


__all__ = [
    "list_available_money_pool_years",
    "get_money_pool_receivable_amount",
]