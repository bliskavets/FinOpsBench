import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # all tools assume the database was already generated here

def _fetch_one(query: str, params: tuple = ()):  # helper (not exposed as a tool)
    """Execute a SELECT that returns a single row with a single column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ----------------------------- Public tools -----------------------------

def list_available_nol_periods() -> List[str]:
    """
    Return a list with the textual labels for every NOL carry-forward expiry
    period that exists in the database (e.g. "2009 to 2013").
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT period FROM nol_carryforwards WHERE period != 'total' ORDER BY start_year")
    periods = [row[0] for row in cur.fetchall()]
    conn.close()
    return periods

def get_federal_nol_amount(period_label: str) -> int:
    """
    Given a textual period label (exact match as returned by
    list_available_nol_periods or the special label "total"), return the
    federal net operating loss amount (in thousands of dollars) associated
    with that period.
    """
    amount = _fetch_one(
        "SELECT federal FROM nol_carryforwards WHERE period = ?", (period_label,)
    )
    if amount is None:
        raise ValueError(f"Unknown period label: {period_label}")
    return amount

def calculate_percentage(part: int, whole: int, ndigits: int = 2) -> str:
    """
    Utility function that converts a numerator and denominator into a string
    percentage with the requested number of decimal places (defaults to 2).

    Example:
        >>> calculate_percentage(2, 8)
        '25.00%'
    """
    if whole == 0:
        raise ZeroDivisionError("Denominator 'whole' cannot be zero.")
    pct = (part / whole) * 100.0
    return f"{pct:.{ndigits}f}%"