import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # SQLite URL for read-only mode; works on Python ≥3.4.
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#                               CORE TOOLS
# ---------------------------------------------------------------------------

def get_excess_current_over_lifo(year: int) -> float:
    """
    Return the disclosed "excess of current cost over LIFO cost" for the
    given fiscal year.

    Parameters
    ----------
    year : int
        Four-digit fiscal year (e.g. 2009).

    Returns
    -------
    float
        Dollar amount expressed in *millions* of USD.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT excess_current_over_lifo_million FROM inventory_costs WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year} not found in inventory_costs table.")
        return float(row[0])


def calculate_percentage_change(new_value: float, old_value: float) -> str:
    """
    Compute the percentage change from *old_value* to *new_value*.

    The result is rounded to the nearest whole percentage and returned as a
    string with a trailing percent sign (e.g. "12%", "-3%").
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")

    pct = (new_value - old_value) / old_value * 100.0
    return f"{int(round(pct))}%"


# ---------------------------------------------------------------------------
#                      OPTIONAL UTILITY / INSPECTION TOOLS
# ---------------------------------------------------------------------------

def list_years_available() -> List[int]:
    """Return a sorted list of fiscal years for which disclosures exist."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM inventory_costs ORDER BY year;")
        return [int(r[0]) for r in cur.fetchall()]