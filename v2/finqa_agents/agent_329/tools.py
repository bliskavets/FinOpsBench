import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------
# Helper (internal) function
# ---------------------------

def _fetch_one(query: str, params: tuple) -> Optional[float]:
    """Internal helper that runs a SELECT query and returns the first column of the first row (or None)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

# ---------------------------
# Exposed Tools
# ---------------------------

def get_cross_border_total(year: int) -> float:
    """Return the total cross-border outstandings (in millions of USD) for the given year.

    Example: get_cross_border_total(2008) → 7880.0
    """
    result = _fetch_one(
        "SELECT amount_million FROM cross_border_totals WHERE year = ?;",
        (year, ),
    )
    if result is None:
        raise ValueError(f"No cross-border total found for year {year}")
    return float(result)

def get_cross_border_percentage(year: int) -> float:
    """Return the percentage that cross-border outstandings represent of consolidated total assets for the given year.

    The value is returned as the raw percentage number (e.g., 5.0 for 5%).
    """
    result = _fetch_one(
        "SELECT percentage FROM cross_border_percentages WHERE year = ?;",
        (year, ),
    )
    if result is None:
        raise ValueError(f"No percentage found for year {year}")
    return float(result)