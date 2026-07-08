import sqlite3
from datetime import date, datetime
from typing import List, Dict, Any, Optional

# NOTE: the augmented DB generator writes to this exact file name by default
DB_PATH = "synthetic_finance.db"

# -------------------------------------------------------------
# Internal helpers (NOT exposed via __all__)
# -------------------------------------------------------------

def _open_conn(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Open a read-only sqlite connection (auto row-dict mapping)"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

# -------------------------------------------------------------
# Core tools that are actually useful for answering the question
# -------------------------------------------------------------

def find_repurchase_period_ids_overlapping_month(year: int, month: int) -> List[int]:
    """Return *IDs* of repurchase periods that overlap the given calendar month.

    Splitting ID discovery from data retrieval forces the agent to perform at
    least two hops to obtain any numeric information about a period.
    """
    first_day = date(year, month, 1)
    # compute first day of next month (acts as exclusive upper bound)
    if month == 12:
        next_month_first = date(year + 1, 1, 1)
    else:
        next_month_first = date(year, month + 1, 1)

    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM repurchase_periods
            WHERE period_start < ? AND period_end >= ?
            """,
            (next_month_first.isoformat(), first_day.isoformat()),
        )
        return [row[0] for row in cur.fetchall()]


def get_repurchase_summary(period_id: int) -> Dict[str, Any]:
    """Fetch the disclosure numbers for a single repurchase period.

    Returned keys:
        shares_purchased (int)
        average_price_per_share (float)
        shares_purchased_program (int)
        amount_available_millions (float)
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT shares_purchased, average_price_per_share,
                   shares_purchased_program, amount_available_millions
            FROM repurchase_summaries
            WHERE period_id = ?
            """,
            (period_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No summary found for period_id {period_id}")
        return dict(row)


def calculate_value_in_millions(shares: int, average_price_per_share: float, *, rounding: int = 2) -> float:
    """Utility to translate share & price into total dollar amount (in millions)."""
    value_mn = shares * average_price_per_share / 1_000_000
    return round(value_mn, rounding)

# Convenient wrapper – but **still** requires two hops (IDs then summaries).

def aggregate_monthly_repurchase_value(year: int, month: int, *, rounding: int = 1) -> float:
    """Compute total dollar value (mn) of all repurchases within month."""
    period_ids = find_repurchase_period_ids_overlapping_month(year, month)
    total = 0.0
    for pid in period_ids:
        summ = get_repurchase_summary(pid)
        total += summ['shares_purchased'] * summ['average_price_per_share'] / 1_000_000
    return round(total, rounding)

# -------------------------------------------------------------
# Distractor / decoy tools (not necessary for the task)
# -------------------------------------------------------------

def get_closing_price(trade_date: str) -> Optional[float]:
    """Return the closing share price for a given ISO date or None if missing."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT closing_price FROM stock_prices WHERE trade_date = ?",
            (trade_date,),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


def list_treasury_transactions(start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """Return treasury share issuances/repurchases between dates (inclusive).
    The information is unrelated to the share-repurchase disclosure but may
    look tempting to an agent.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT txn_date, txn_type, shares, price
            FROM treasury_transactions
            WHERE txn_date BETWEEN ? AND ?
            ORDER BY txn_date
            """,
            (start_date, end_date),
        )
        rows = cur.fetchall()
        return [dict(r) for r in rows]

# -------------------------------------------------------------
# Public export list
# -------------------------------------------------------------
__all__ = [
    "find_repurchase_period_ids_overlapping_month",
    "get_repurchase_summary",
    "calculate_value_in_millions",
    "aggregate_monthly_repurchase_value",
    # decoy helpers
    "get_closing_price",
    "list_treasury_transactions",
]