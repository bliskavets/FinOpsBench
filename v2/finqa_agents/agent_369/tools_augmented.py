import sqlite3
from typing import List, Tuple, Optional

"""tools_augmented.py
A richer set of abstractions on top of the augmented synthetic database that
store information about unrecognised tax benefits and some unrelated noise.
Each public function acts as a *tool* that an agent can call.

The database is created by `synthetic_db_generator_augmented.py` and by default
lives at `synthetic_finance.db` in the current working directory.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run a query that is expected to return a single row and close the DB."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_available_years() -> List[int]:
    """Return the list of years for which any tax-benefit data are stored."""
    rows = _fetchall("SELECT DISTINCT year FROM tax_benefit_balances ORDER BY year")
    return [r[0] for r in rows]


def get_tax_benefit_balance(year: int, period: str) -> float:
    """Return the balance of unrecognised tax benefits for a given year and period.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2007)
    period : str
        Either 'beginning' or 'ending' (case-insensitive). Any other value
        raises a ValueError.
    """
    period_norm = period.strip().lower()
    if period_norm not in {"beginning", "ending"}:
        raise ValueError("period must be 'beginning' or 'ending'")
    row = _fetchone(
        "SELECT balance FROM tax_benefit_balances WHERE year = ? AND period = ?",
        (year, period_norm),
    )
    if row is None:
        raise ValueError(f"No balance stored for year={year}, period='{period_norm}'")
    return row[0]


def get_beginning_balance(year: int) -> float:
    """Shortcut to fetch the *beginning* balance for a given year."""
    return get_tax_benefit_balance(year, "beginning")


def get_ending_balance(year: int) -> float:
    """Shortcut to fetch the *ending* balance for a given year."""
    return get_tax_benefit_balance(year, "ending")


def list_tax_benefit_movements(year: int) -> List[Tuple[str, float]]:
    """Return the reconciliation line-items (description, amount) for a year."""
    rows = _fetchall(
        "SELECT item, amount FROM tax_benefit_movements WHERE year = ? ORDER BY id",
        (year,),
    )
    return rows


def compute_net_movement(year: int) -> float:
    """Return the net change (sum of movements) in unrecognised tax benefits for a year."""
    movements = list_tax_benefit_movements(year)
    return sum(amount for _, amount in movements)

# ----------------------------- Noise / Distractor tools --------------------

def get_tax_expense_components(year: int) -> Tuple[float, float]:
    """Return the (current, deferred) income-tax expense components for a year.
    This information is *not* required for solving the main task, but is exposed
    to add realism and potential distractions.
    """
    row = _fetchone(
        "SELECT current, deferred FROM tax_expenses WHERE year = ?", (year,)
    )
    if row is None:
        raise ValueError(f"No tax expense data for year {year}.")
    return row  # (current, deferred)


__all__ = [
    # primary tools
    "get_available_years",
    "get_tax_benefit_balance",
    "get_beginning_balance",
    "get_ending_balance",
    "list_tax_benefit_movements",
    "compute_net_movement",
    # noise tools
    "get_tax_expense_components",
]
