"""
Tools for querying synthetic_finance.db (non-augmented version)
==============================================================
Each tool is an independent, human-readable function that performs a single
piece of work.  There is deliberately **no raw SQL interface** – the agent must
use these abstractions to gather the information required to answer the
question.

The tools provided at this stage are the minimum set necessary to compute the
average employee stock-purchase share price for a given year.
"""

import sqlite3
from typing import Dict, List

_DB_PATH = "synthetic_finance.db"  # default database file created by the generator


def _get_connection(db_path: str = _DB_PATH):
    """Internal helper to open the SQLite database in read-only mode."""
    # URI mode so the database is opened read-only; avoids accidental writes
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a list of all calendar years for which purchase price data exists."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT DISTINCT year FROM purchase_prices ORDER BY year DESC;")
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()


def get_purchase_prices_for_year(year: int) -> Dict[str, float]:
    """Return a mapping {period -> price} for the specified calendar year.

    Example output for year 2012:
        {"H1": 34.52, "H2": 42.96}
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT period, price
            FROM purchase_prices
            WHERE year = ?
            ORDER BY period;
            """,
            (year,),
        )
        rows = cur.fetchall()
        return {period: price for period, price in rows}
    finally:
        conn.close()


def compute_average(values: List[float]) -> float:
    """Return the arithmetic mean of the supplied numeric values."""
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(values) / len(values)


__all__ = [
    "list_available_years",
    "get_purchase_prices_for_year",
    "compute_average",
]