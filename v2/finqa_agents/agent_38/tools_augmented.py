import os
import sqlite3
from typing import List, Dict, Optional

# Environment variable or default path for the SQLite DB produced by
# synthetic_db_generator_augmented.py
_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_conn(db_path: Optional[str] = None):
    """Return a read-only connection to the finance DB (raise if missing)."""
    path = db_path or _DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Synthetic finance DB not found at '{path}'. Did you run the generator?"
        )
    return sqlite3.connect(path)


# ---------------------------------------------------------------------------
# Repurchase-related public API (these are the *useful* tools)
# ---------------------------------------------------------------------------

def get_yearly_repurchase_total(year: int) -> int:
    """Total shares repurchased in a calendar year (from repurchase_summary_yearly)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT total_shares FROM repurchase_summary_yearly WHERE year = ?;""",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No yearly repurchase data present for {year}.")
        return row[0]


def get_monthly_repurchase_shares(year: int, month: int) -> int:
    """Shares repurchased in *month* of *year* (from repurchase_monthly_summary)."""
    if month < 1 or month > 12:
        raise ValueError("month must be between 1 and 12 inclusive")

    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total_shares
            FROM repurchase_monthly_summary
            WHERE year = ? AND month = ?;
            """,
            (year, month),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No repurchase information for {year}-{month:02d}.")
        return row[0]


def get_quarter_months(quarter: int) -> List[int]:
    """Return the list of month numbers (ints) that belong to a fiscal quarter.

    Q1 -> [1, 2, 3]
    Q2 -> [4, 5, 6]
    Q3 -> [7, 8, 9]
    Q4 -> [10, 11, 12]
    """
    if quarter not in (1, 2, 3, 4):
        raise ValueError("quarter must be 1, 2, 3, or 4")
    start = 3 * (quarter - 1) + 1
    return [start, start + 1, start + 2]


# ---------------------------------------------------------------------------
# Convenience wrappers (make multi-hop plans possible)
# ---------------------------------------------------------------------------

def get_quarterly_repurchase_total(year: int, quarter: int) -> int:
    """Sum monthly repurchases within a quarter (uses get_monthly_repurchase_shares)."""
    months = get_quarter_months(quarter)
    return sum(get_monthly_repurchase_shares(year, m) for m in months)


# ---------------------------------------------------------------------------
# Distraction / non-essential tools (useful for realism but *not* required)
# ---------------------------------------------------------------------------

def get_quarterly_eps(year: int, quarter: int) -> float:
    """Return earnings-per-share for a fiscal quarter (noise – not required)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT earnings_per_share
            FROM quarterly_earnings
            WHERE fiscal_year = ? AND fiscal_quarter = ?;
            """,
            (year, quarter),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Quarterly EPS not found – maybe out-of-range inputs.")
        return row[0]


def list_repurchase_programs() -> List[Dict]:
    """Return basic info for all share-repurchase authorisations (noise)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT id, program_name, authorised_shares, start_date, end_date
               FROM repurchase_programs;"""
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


def get_employee_stock_grants_for_month(year: int, month: int) -> int:
    """Total shares granted to employees in a given month (irrelevant noise)."""
    if month < 1 or month > 12:
        raise ValueError("month must be 1-12")
    with _get_conn() as conn:
        cur = conn.cursor()
        pattern = f"{year}-{month:02d}-%"
        cur.execute(
            """
            SELECT COALESCE(SUM(shares), 0)
            FROM employee_stock_grants
            WHERE grant_date LIKE ?;
            """,
            (pattern,),
        )
        return cur.fetchone()[0]


__all__ = [
    # Primary tools
    "get_yearly_repurchase_total",
    "get_monthly_repurchase_shares",
    "get_quarter_months",
    "get_quarterly_repurchase_total",
    # Extra (distracting) tools
    "get_quarterly_eps",
    "list_repurchase_programs",
    "get_employee_stock_grants_for_month",
]