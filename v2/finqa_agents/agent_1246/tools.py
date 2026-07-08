import sqlite3
from typing import List, Tuple, Dict, Any

# Default path for the synthetic database that all tools will use.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper / Infrastructure layer (kept private – not meant to be called by LLM)
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH):
    """Internal helper for obtaining a read-only SQLite connection."""
    # Using URI mode so the DB is opened read-only (safety against accidental writes).
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# -----------------------------
# Public tools for the LLM agent
# -----------------------------

def fetch_debt_summary(year: int) -> List[Tuple[str, float]]:
    """
    Return the list of (line_item, amount_mil) for the specified fiscal year.

    Example use-case:
        rows_2015 = fetch_debt_summary(2015)
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT line_item, amount_mil
            FROM debt_summary
            WHERE fiscal_year = ?
            """,
            (year,),
        )
        return cur.fetchall()
    finally:
        conn.close()


def extract_total_debt(debt_rows: List[Tuple[str, float]]) -> float:
    """
    Given the rows returned by `fetch_debt_summary`, extract the amount corresponding
    to the line item labelled exactly "total debt" (case-insensitive).
    Raises ValueError if not found.
    """
    for item, amount in debt_rows:
        if item.lower().strip() == "total debt":
            return amount
    raise ValueError("'total debt' line not found in provided rows")


def compute_percentage_change(current_value: float, previous_value: float) -> float:
    """
    Compute the percentage change from `previous_value` to `current_value`.

    The returned value is **not** rounded, leaving post-processing decisions to
    the caller. Division-by-zero or missing values raise a ValueError.
    """
    if previous_value == 0:
        raise ValueError("Cannot compute percentage change with a previous value of 0")
    return (current_value - previous_value) / previous_value * 100.0
