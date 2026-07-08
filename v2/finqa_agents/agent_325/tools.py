import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default database location


def _get_connection(db_path: Optional[str] = None):
    """Internal helper to obtain a read-only SQLite connection."""
    path = db_path or DB_PATH
    return sqlite3.connect(path)


# ---------------------------------------------------------------------------
# Data-access tools
# ---------------------------------------------------------------------------

def get_effect_value(effect_type: str, year: int, db_path: Optional[str] = None) -> float:
    """
    Retrieve the numeric value stored in the tax_effects table for a specific
    effect_type and year.

    Parameters
    ----------
    effect_type : str
        A string key such as "effects_foreign_ops_tax_credits".
    year : int
        The fiscal year to look up (e.g. 2004, 2005, 2006).
    db_path : str, optional
        Custom path to the SQLite database. Defaults to the bundled DB.

    Returns
    -------
    float
        The value associated with the (effect_type, year) pair.
    """
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT value FROM tax_effects WHERE effect_type = ? AND year = ?", (effect_type, year)
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No entry found for effect_type='{effect_type}' and year={year}.")
    return row[0]


# ---------------------------------------------------------------------------
# Numeric helper tools (calculation layer)
# ---------------------------------------------------------------------------

def compute_absolute_change(new_value: float, old_value: float) -> float:
    """
    Compute the arithmetic change between two numbers: new_value − old_value.
    Useful for building multi-step reasoning chains where the agent first gets
    raw numbers and then derives intermediate differences.
    """
    return new_value - old_value


def compute_percentage_change(new_value: float, old_value: float) -> float:
    """
    Return the percentage change from old_value to new_value expressed as a
    percentage (not a ratio). For example, old=10, new=15 → 50.0

    The formula is ((new − old) / |old|) × 100.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change because old_value is zero.")
    return ((new_value - old_value) / abs(old_value)) * 100.0
