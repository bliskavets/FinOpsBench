import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def fetch_year_end_balance(year: int) -> float:
    """
    Retrieve the year-end balance of unrecognized tax benefits (in millions of USD)
    for the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year for which to obtain the balance.

    Returns
    -------
    float
        Balance (in millions of USD) as of that fiscal year-end.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT balance_millions
        FROM unrecognized_tax_benefits
        WHERE fiscal_year = ?
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No balance found for fiscal year {year}.")
    return float(row[0])


def compute_difference(start_balance: float, end_balance: float) -> float:
    """
    Compute the net change between two balances.

    Parameters
    ----------
    start_balance : float
        Beginning balance (e.g., prior year).
    end_balance : float
        Ending balance (e.g., current year).

    Returns
    -------
    float
        Net change calculated as (end_balance – start_balance).
    """
    return end_balance - start_balance


def list_available_fiscal_years() -> List[int]:
    """Return a list of fiscal years for which balances are stored (helper / distractor)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT fiscal_year FROM unrecognized_tax_benefits ORDER BY fiscal_year")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years
