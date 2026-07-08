import sqlite3
from pathlib import Path
from typing import List, Dict

DB_PATH = Path("synthetic_finance.db")

########################################
# Helper section – internal utilities #
########################################

def _connect():
    """Return a context-managed SQLite connection to the synthetic DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic database not found at {DB_PATH.resolve()}. Make sure to run the generator first."
        )
    return sqlite3.connect(DB_PATH)

########################################
# Public tools available to the agent #
########################################

def list_all_repurchasing_periods() -> List[Dict[str, str]]:
    """Return every repurchase period recorded in the database with its ISO start and end dates.

    Example element of the returned list:
        {"period_label": "9/30/07 to 10/26/07", "period_start": "2007-09-30", "period_end": "2007-10-26"}
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT period_label, period_start, period_end
               FROM issuer_purchases
               WHERE period_start IS NOT NULL  -- skip the summary row
            """
        )
        rows = [
            {
                "period_label": r[0],
                "period_start": r[1],
                "period_end": r[2],
            }
            for r in cur.fetchall()
        ]
    return rows


def get_periods_on_or_after(date_iso: str) -> List[str]:
    """Return period labels whose starting date is **on or after** the provided ISO date (YYYY-MM-DD)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT period_label FROM issuer_purchases
               WHERE period_start >= ?;""",
            (date_iso,),
        )
        return [r[0] for r in cur.fetchall()]


def get_total_shares_for_period(period_label: str) -> int:
    """Return the number of shares repurchased (column (a)) during the given period."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT total_shares FROM issuer_purchases WHERE period_label = ?;""",
            (period_label,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown period label: {period_label}")
        return int(row[0])


def get_total_shares_overall_2007() -> int:
    """Return the total number of shares repurchased in 2007 (the value from the 'total' summary row)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT total_shares FROM issuer_purchases WHERE period_label = 'total';"""
        )
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("Summary row not found in database.")
        return int(row[0])


def compute_percentage(part: int, whole: int, decimals: int = 1) -> str:
    """Utility tool – return `part / whole * 100` rounded to the requested decimals, suffixed with '%'."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with a zero denominator.")
    percentage = round(part / whole * 100, decimals)
    # Format trailing zeros the same way the disclosure does (e.g. 74.0%)
    formatted = f"{percentage:.{decimals}f}%" if decimals > 0 else f"{int(percentage)}%"
    return formatted

#################################################
# Additional utility that is NOT strictly needed
#################################################

def get_average_price_paid(period_label: str) -> float:
    """Return the average price paid per share in the specified period.
    This is *not* required for the main question but may be helpful for other analyses."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT avg_price FROM issuer_purchases WHERE period_label = ?;""",
            (period_label,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown period label: {period_label}")
        return float(row[0])