import sqlite3
from typing import List, Tuple, Dict

# -----------------------------------------------------------------------------
# tools.py – High-level utilities for accessing the synthetic finance database
# -----------------------------------------------------------------------------
# Each function defined here is a TOOL that can be invoked by an agentic model.
# No function exposes raw SQL – every tool provides a meaningful, human readable
# abstraction over the underlying data.
# -----------------------------------------------------------------------------

DEFAULT_DB_PATH = "synthetic_finance.db"

def _open_connection(db_path: str = DEFAULT_DB_PATH):
    """Internal helper to open a SQLite connection (read-only)."""
    # The URI with mode=ro makes the connection fail loudly if DB is missing.
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# -----------------------------------------------------------------------------
# TOOL 1
# -----------------------------------------------------------------------------

def list_rnd_expense_years(db_path: str = DEFAULT_DB_PATH) -> List[int]:
    """
    Return a sorted list of all fiscal years for which R&D expense data is
    available.
    """
    with _open_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM rnd_expenses ORDER BY year")
        rows = cur.fetchall()
    return [row[0] for row in rows]

# -----------------------------------------------------------------------------
# TOOL 2
# -----------------------------------------------------------------------------

def fetch_rnd_expense(year: int, db_path: str = DEFAULT_DB_PATH) -> float:
    """
    Given a fiscal year, return the company’s research & development expense
    for that year (in millions of USD).
    Raises:
        ValueError – if the year is not present in the database.
    """
    with _open_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT expense_million FROM rnd_expenses WHERE year = ?", (year,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No R&D expense data found for year {year}.")
    return float(row[0])

# -----------------------------------------------------------------------------
# TOOL 3 (utility)
# -----------------------------------------------------------------------------

def compute_percentage_change(old_value: float, new_value: float) -> str:
    """
    Compute the percentage change from 'old_value' to 'new_value' and return it
    as a formatted string with one decimal place followed by the percent sign.
    The formula used is: (new - old) / old * 100.
    Example: old=104, new=85  -> "-18.3%".
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from 0.")
    pct = (new_value - old_value) / old_value * 100
    pct_rounded = round(pct, 1)
    return f"{pct_rounded}%"

# -----------------------------------------------------------------------------
# End of tools.py
# -----------------------------------------------------------------------------