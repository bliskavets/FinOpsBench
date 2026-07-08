import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper (internal) ----------------------------------------------------------
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    """Return a sqlite3 connection to the synthetic finance database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH} – run synthetic_db_generator.py first."
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# TOOL 1 ---------------------------------------------------------------------
# ---------------------------------------------------------------------------

def fetch_year_end_allowance_balance(year: int) -> float:
    """
    Return the balance of the allowance for uncollectible accounts that was
    reported as of December 31 for the specified year.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2018).

    Returns
    -------
    float
        Signed balance amount for the allowance account (negative indicates a
        credit balance, positive indicates a debit balance).
    """
    con = _connect()
    cur = con.cursor()
    cur.execute(
        "SELECT balance_dec31 FROM allowance_balances WHERE year = ?;", (year,)
    )
    row = cur.fetchone()
    con.close()
    if row is None:
        raise ValueError(f"No balance recorded for year {year}.")
    return float(row[0])

# ---------------------------------------------------------------------------
# TOOL 2 ---------------------------------------------------------------------
# ---------------------------------------------------------------------------

def get_year_end_balances(start_year: int, end_year: int) -> List[Tuple[int, float]]:
    """
    Retrieve year-end allowance balances for a closed interval of years.

    This utility can be useful when a user needs to inspect multiple years at
    once rather than calling `fetch_year_end_allowance_balance` repeatedly.

    Parameters
    ----------
    start_year : int
    end_year   : int

    Returns
    -------
    list of tuples
        Each tuple is (year, balance).
    """
    if end_year < start_year:
        raise ValueError("end_year must be greater than or equal to start_year")

    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT year, balance_dec31
        FROM allowance_balances
        WHERE year BETWEEN ? AND ?
        ORDER BY year;
        """,
        (start_year, end_year),
    )
    rows = cur.fetchall()
    con.close()

    if not rows:
        raise ValueError("No data found for the specified range of years.")
    return [(int(r[0]), float(r[1])) for r in rows]

# ---------------------------------------------------------------------------
# TOOL 3 ---------------------------------------------------------------------
# ---------------------------------------------------------------------------

def compute_numeric_difference(value1: float, value2: float, absolute: bool = True) -> float:
    """
    Compute the difference between two numeric values.

    By default, the function returns the absolute difference to mirror wording
    such as "decrease" or "increase" when direction is not important. If you
    need a signed difference, set `absolute=False`.

    Parameters
    ----------
    value1, value2 : float
        Numeric values to compare.
    absolute : bool, default True
        Whether to return the absolute value of the difference.

    Returns
    -------
    float
        The (absolute) difference between the two numbers.
    """
    diff = value1 - value2
    return abs(diff) if absolute else diff

# ---------------------------------------------------------------------------
# TOOL 4 (non-essential, informational) --------------------------------------
# ---------------------------------------------------------------------------

def describe_accounting_meaning_of_allowance() -> str:
    """
    Provide a short textual description of what an "allowance for uncollectible
    accounts" is in financial reporting terms. This tool is informational and
    not strictly required to compute numeric answers, but may help an agent
    reason about the context.
    """
    return (
        "The allowance for uncollectible accounts (also called allowance for bad debts) "
        "is a contra-asset account that represents the portion of accounts receivable "
        "a company does not expect to collect. It carries a credit (negative) balance "
        "and is netted against gross receivables on the balance sheet."
    )

__all__ = [
    "fetch_year_end_allowance_balance",
    "get_year_end_balances",
    "compute_numeric_difference",
    "describe_accounting_meaning_of_allowance",
]