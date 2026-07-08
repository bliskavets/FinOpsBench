import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Tuple, List, Dict

"""
Augmented toolset that sits on top of the *augmented* synthetic_finance.db.
Only these public helpers can be invoked by the outside agent.  They are
purpose-built so that the *correct* solution path requires **multiple** tool
calls (Q-range → aggregate → compute) while also exposing a few tempting
short-cuts that will lead to the *wrong* answer.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal low-level helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------


def _connect():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file {DB_PATH} not found. Run synthetic_db_generator_augmented.py first."
        )
    return sqlite3.connect(DB_PATH)


def _quarter_to_month_range(quarter: str) -> Tuple[int, int]:
    """Return the (start_month, end_month) for a fiscal quarter label like 'Q1'."""
    mapping = {
        "Q1": (1, 3),
        "Q2": (4, 6),
        "Q3": (7, 9),
        "Q4": (10, 12),
    }
    if quarter not in mapping:
        raise ValueError("Quarter must be one of Q1, Q2, Q3, Q4")
    return mapping[quarter]


# ---------------------------------------------------------------------------
# PUBLIC TOOLS (visible to the agent)
# ---------------------------------------------------------------------------


def get_quarter_date_range(year: int, quarter: str) -> Tuple[str, str]:
    """Return ISO-8601 strings (yyyy-mm-dd) for the first and last day of the
    requested fiscal quarter.  Example: get_quarter_date_range(2008, 'Q1') →
    ('2008-01-01', '2008-03-31')."""
    start_month, end_month = _quarter_to_month_range(quarter)
    start_date = datetime(year, start_month, 1).strftime("%Y-%m-%d")
    # Compute the last day of *end_month*
    if end_month in {1, 3, 5, 7, 8, 10, 12}:
        last_day = 31
    elif end_month == 2:
        # Very naïve leap-year check is good enough for our synthetic data
        last_day = 29 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 28
    else:
        last_day = 30
    end_date = datetime(year, end_month, last_day).strftime("%Y-%m-%d")
    return start_date, end_date


def sum_repurchase_shares_in_date_range(start_date: str, end_date: str) -> int:
    """Aggregate *shares* executed across **all** repurchase batches whose
    execution_date falls inside the closed interval [start_date, end_date].
    The value returned is *absolute number of shares* (NOT in millions)."""
    with _connect() as con:
        cur = con.execute(
            """
            SELECT COALESCE(SUM(shares), 0)
              FROM repurchase_batches
             WHERE execution_date BETWEEN ? AND ?
            """,
            (start_date, end_date),
        )
        total = cur.fetchone()[0]
    return int(total)


def sum_repurchase_cost_in_date_range(start_date: str, end_date: str) -> float:
    """Aggregate *total_cost* in USD across repurchase batches in the same date
    range.  Returns the absolute USD amount (not in millions)."""
    with _connect() as con:
        cur = con.execute(
            """
            SELECT COALESCE(SUM(total_cost), 0.0)
              FROM repurchase_batches
             WHERE execution_date BETWEEN ? AND ?
            """,
            (start_date, end_date),
        )
        total_cost = cur.fetchone()[0]
    return float(total_cost)


def compute_average_price_per_share(total_shares: int, total_cost: float) -> float:
    """Compute *average cost per share* given raw absolute totals.  Returns a
    Python float rounded to **2** decimal places for convenience."""
    if total_shares == 0:
        raise ZeroDivisionError("Cannot divide by zero – total_shares is zero.")
    avg = total_cost / total_shares
    return round(avg, 2)

# ---------------------------------------------------------------------------
# ️❗ Distractor / convenience helpers – may yield WRONG answer
# ---------------------------------------------------------------------------


def get_legacy_average_price(year: int, quarter: str) -> float:
    """Fetch the *legacy* average price from the deprecated aggregated table.  The
    table contains an **inaccurate** share count for certain periods (notably
    2008-Q1).  Agents that rely on this helper will most likely produce the
    wrong final answer.  The function still performs the cost/shares division
    so that it *looks* authoritative."""
    with _connect() as con:
        cur = con.execute(
            "SELECT shares_million, cost_million FROM repurchases WHERE fiscal_year = ? AND fiscal_quarter = ?;",
            (year, quarter),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("No legacy data for given period.")
    shares_mil, cost_mil = row
    if shares_mil == 0:
        raise ZeroDivisionError("Legacy data reports zero shares – cannot compute average.")
    avg = (cost_mil * 1_000_000) / (shares_mil * 1_000_000)
    return round(avg, 2)


def get_program_authorization_amount(program_id: int) -> float:
    """Return the *authorized* dollar amount (in millions) for a specific stock-
    repurchase program.  Mainly provided as contextual noise."""
    with _connect() as con:
        cur = con.execute(
            "SELECT authorization_million FROM programs WHERE program_id = ?;",
            (program_id,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("Unknown program_id.")
    return float(row[0])
