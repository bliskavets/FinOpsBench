import os
import sqlite3
from typing import Optional, Tuple, List

# Environment variable allows external runner to point to the db.  Default name
# matches the generators.
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ----------------------------- Low-level helpers -----------------------------

def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Utility SQL wrapper that returns the first row or None."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic DB not found at {_DB_PATH}. Generate it first.")
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ----------------------------- Public tools ---------------------------------

def find_company_id(company_name: str) -> Optional[int]:
    """
    Given the full legal name of a company, return its internal identifier in
    the synthetic financial database.

    Returns None if the company is not present.
    """
    row = _fetch_one(
        "SELECT company_id FROM company WHERE name = ?;",
        (company_name,)
    )
    return None if row is None else row[0]


def find_account_id(company_id: int, account_name: str) -> Optional[int]:
    """
    For a specific company, return the internal ID of the requested financial
    account (e.g. "Money Pool", "Accounts Receivable").  Case-sensitive match.
    Returns None when not found.
    """
    row = _fetch_one(
        """
        SELECT account_id FROM financial_account
         WHERE company_id = ? AND account_name = ?;
        """,
        (company_id, account_name),
    )
    return None if row is None else row[0]


def get_year_end_balance(company_id: int, account_id: int, year: int) -> Optional[int]:
    """
    Retrieve the 31-December balance (in thousands of dollars) for the given
    company/account/year trio. Positive = receivable/asset, Negative = payable/liability.
    """
    row = _fetch_one(
        """
        SELECT balance_thousands FROM year_end_balance
         WHERE company_id = ? AND account_id = ? AND year = ?;
        """,
        (company_id, account_id, year),
    )
    return None if row is None else row[0]


def compute_cash_flow_effect(old_balance_thousands: int, new_balance_thousands: int) -> int:
    """
    Compute the cash-flow impact (in thousands) of the change in a working-capital
    account between two year-end balances.

    Formula
    -------
    change = new − old
    cash_effect = −change
    """
    change = new_balance_thousands - old_balance_thousands
    return -change

# ----------------------------- Distractor tools -----------------------------

def get_account_type(account_id: int) -> Optional[str]:
    """
    Return the classification (ASSET or LIABILITY) for the supplied account ID.
    Useful for analysing balance-sheet composition (not required for the
    current question).
    """
    row = _fetch_one(
        "SELECT account_type FROM financial_account WHERE account_id = ?;",
        (account_id,),
    )
    return None if row is None else row[0]


def total_revenue_for_year(company_id: int, fiscal_year: int) -> int:
    """
    Aggregate the four quarterly revenue figures to obtain full-year revenue
    (in thousands).  Serves as a distraction from the working-capital task.
    """
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COALESCE(SUM(revenue_thousands),0) FROM quarterly_income
         WHERE company_id = ? AND fiscal_year = ?;
        """,
        (company_id, fiscal_year),
    )
    total, = cur.fetchone()
    conn.close()
    return total
