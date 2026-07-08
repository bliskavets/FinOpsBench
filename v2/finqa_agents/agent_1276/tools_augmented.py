import sqlite3
from typing import List, Optional

"""
A richer collection of helper utilities that sit **on top** of the augmented
SQLite database produced by `synthetic_db_generator_augmented.py`.
The functions below purposefully break the path to the final numeric answer
into several smaller hops so that an agent must chain them together.

Only a subset of the helpers is actually required for the optimal reasoning
route; the rest add plausible‐looking, but ultimately irrelevant, branches.
"""

DB_PATH = "synthetic_finance.db"  # default path used throughout the environment

# ---------------------------------------------------------------------------
# Internal helpers (not meant to be called by the agent directly)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Run a SELECT query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetchone(query: str, params: tuple = ()) -> Optional[tuple]:
    """Run a SELECT query and return the first row (or None)."""
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Public tools – high-level abstractions exposed to the agent
# ---------------------------------------------------------------------------

# 1. Discovery helpers -------------------------------------------------------

def list_available_loans() -> List[str]:
    """Return a list with the *names* of all loans present in the database."""
    rows = _fetchall("SELECT loan_name FROM loans ORDER BY loan_name;")
    return [r[0] for r in rows]


def get_loan_id(loan_name: str) -> int:
    """Obtain the internal identifier for a given loan name."""
    row = _fetchone("SELECT loan_id FROM loans WHERE loan_name = ?;", (loan_name,))
    if row is None:
        raise ValueError(f"Loan named '{loan_name}' not found.")
    return int(row[0])

# 2. Transaction-level helpers ----------------------------------------------

def sum_transactions_by_type(loan_name: str, year: int, tx_type: str) -> float:
    """Return the total amount (in millions) of *tx_type* transactions for
    the specified loan and fiscal year.
    Example usage: principal payments for 2015.
    """
    loan_id = get_loan_id(loan_name)
    row = _fetchone(
        """
        SELECT SUM(amount_million)
        FROM loan_transactions
        WHERE loan_id = ? AND year = ? AND tx_type = ?;
        """,
        (loan_id, year, tx_type),
    )
    return float(row[0] or 0.0)


def list_transactions(loan_name: str, year: int) -> List[dict]:
    """Return *all* transactions (as dictionaries) for the given loan & year."""
    loan_id = get_loan_id(loan_name)
    rows = _fetchall(
        """
        SELECT tx_date, tx_type, amount_million
        FROM loan_transactions
        WHERE loan_id = ? AND year = ?
        ORDER BY tx_date;
        """,
        (loan_id, year),
    )
    return [
        {"tx_date": d, "tx_type": t, "amount_million": a} for (d, t, a) in rows
    ]

# 3. Balance-level helpers ----------------------------------------------------

def get_ending_balance_billion(loan_name: str, year: int) -> float:
    """Return the ending balance (in **billions**) for the loan at year-end."""
    loan_id = get_loan_id(loan_name)
    row = _fetchone(
        """
        SELECT ending_balance_bn
        FROM loan_balances
        WHERE loan_id = ? AND year = ?;
        """,
        (loan_id, year),
    )
    if row is None:
        raise ValueError(
            f"No year-end balance recorded for '{loan_name}' in {year}."
        )
    return float(row[0])

# 4. Unit conversion helpers --------------------------------------------------

def convert_million_to_dollars(millions: float) -> float:
    """Convert millions of USD to raw dollars."""
    return millions * 1_000_000


def convert_billion_to_dollars(billions: float) -> float:
    """Convert billions of USD to raw dollars."""
    return billions * 1_000_000_000

# 5. Generic math helpers ----------------------------------------------------

def calculate_percentage(numerator: float, denominator: float) -> str:
    """Return *numerator* as a percentage of *denominator*, nicely formatted."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    pct = (numerator / denominator) * 100
    return f"{pct:.0f}%" if pct.is_integer() else f"{pct:.2f}%"

# ---------------------------------------------------------------------------
# Distraction / noise helpers (not needed for the answer) --------------------
# ---------------------------------------------------------------------------

def total_interest_paid(loan_name: str, year: int) -> float:
    """Sum of interest payments (in millions) – mostly a red herring."""
    return sum_transactions_by_type(loan_name, year, "interest_payment")


def total_fees_paid(loan_name: str, year: int) -> float:
    """Sum of miscellaneous fees (in millions) – also not required."""
    return sum_transactions_by_type(loan_name, year, "fee")
