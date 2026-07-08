import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # Default path; the agent can overwrite by monkey-patching if needed

# -----------------------------------------------------------------------------
# Internal helper ( NOT exposed as a tool )
# -----------------------------------------------------------------------------

def _fetch_single_value(year: int, metric: str, db_path: str = DB_PATH) -> float:
    """Low-level helper that fetches a single numeric value from the DB."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount FROM cash_flow_summary
        WHERE year = ? AND metric = ?
        """,
        (year, metric),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No entry for year={year}, metric='{metric}'.")
    return float(row[0])

# -----------------------------------------------------------------------------
# Public tools (exposed to the agent)
# -----------------------------------------------------------------------------


def list_available_metrics(year: int) -> List[str]:
    """Return a list of all metric names recorded for a given fiscal year."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """SELECT metric FROM cash_flow_summary WHERE year = ?""", (year,)
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_cash_beginning_of_period(year: int) -> float:
    """Return the cash & cash equivalents balance at the *beginning* of the specified year."""
    return _fetch_single_value(year, "cash_and_cash_equivalents_beginning")


def get_cash_end_of_period(year: int) -> float:
    """Return the cash & cash equivalents balance at the *end* of the specified year."""
    return _fetch_single_value(year, "cash_and_cash_equivalents_end")


def calculate_absolute_change(start_balance: float, end_balance: float) -> float:
    """Given two balances, compute the absolute change (end − start). Negative means a decrease."""
    return end_balance - start_balance


def calculate_percentage_change(start_balance: float, end_balance: float) -> float:
    """Given two balances, compute the percentage change relative to the start balance.

    The formula used is `(start − end) / start * 100` so that a decrease is returned
    as a positive percentage (e.g. 12.84 for a 12.84% drop).
    """
    if start_balance == 0:
        raise ZeroDivisionError("Start balance cannot be zero when computing percentage change.")
    return (start_balance - end_balance) / start_balance * 100.0
