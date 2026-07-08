import sqlite3
from pathlib import Path
from typing import Tuple, Dict

DB_PATH = Path(__file__).with_name("synthetic_finance.db")

# ----------------------------------------------------------------------------------
# Low-level helper (NON-exported): open a read-only database connection
# ----------------------------------------------------------------------------------

def _get_connection():
    """Return a *read-only* SQLite connection to the synthetic database."""
    # URI magic to open in read-only mode so tools cannot mutate state
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ----------------------------------------------------------------------------------
# Exported tool functions
# ----------------------------------------------------------------------------------


def get_beginning_balance(year: int) -> int:
    """
    Return the *beginning* balance (in millions) of the Allowance for Doubtful
    Accounts for the specified fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g. 2016).

    Returns
    -------
    int
        Beginning balance in *millions* of USD.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT beginning_balance FROM allowance_balances WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No beginning balance found for year {year}")
        return row[0]


def get_ending_balance(year: int) -> int:
    """
    Return the *ending* balance (in millions) of the Allowance for Doubtful
    Accounts for the specified fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g. 2016).

    Returns
    -------
    int
        Ending balance in *millions* of USD.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT ending_balance FROM allowance_balances WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No ending balance found for year {year}")
        return row[0]


__all__ = [
    "get_beginning_balance",
    "get_ending_balance",
]