"""tools.py
A minimal set of callable helper-functions ("tools") that an agent can rely on
when reasoning about the inventory question.  They purposefully hide the raw
SQL details and expose only semantically meaningful operations.

All functions are pure (no side effects besides reading from the local SQLite
file) and are designed so that they can be called independently by an agent
that has no knowledge of SQL.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers – *not* exposed as tools (no docstring, no __all__).
# ---------------------------------------------------------------------------

_DB_FILENAME = "synthetic_finance.db"


def _get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic finance DB."""
    if db_path is None:
        db_path = Path(__file__).with_name(_DB_FILENAME)
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file '{db_path}' not found. Please run the generator first."
        )
    # `uri=True` allows us to open the DB read-only.
    return sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tools – everything that appears in __all__ will be visible to the
# agent as a callable function.
# ---------------------------------------------------------------------------

__all__: List[str] = [
    "get_inventory_amount",
    "get_total_inventory",
    "calculate_percentage",
    "format_percentage",
]


# --------------------------- Database access tools --------------------------

def get_inventory_amount(year: int, category: str) -> float:
    """Return the inventory *amount* (in millions of USD) for the given year and
    category.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g., 2007).
    category : str
        One of the inventory categories as stored in the database, such as
        "raw_materials_and_packaging", "work_in_progress", etc.

    Returns
    -------
    float
        The amount (in millions of USD) recorded in the financial statements
        for the requested year/category.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount
            FROM inventories
            WHERE year = ? AND category = ?
            """,
            (year, category),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No inventory data for year={year}, category='{category}'.")
        return float(row[0])


def get_total_inventory(year: int) -> float:
    """Return the *total* inventory amount (in millions of USD) for the given year.

    This is equivalent to calling `get_inventory_amount(year, "total")`, but it
    reads clearer at the call-site and prevents agents from forgetting to use
    the canonical string value for the category.
    """
    return get_inventory_amount(year, "total")


# ----------------------------- Utility tools --------------------------------

def calculate_percentage(numerator: float, denominator: float) -> float:
    """Compute a percentage value given *numerator* and *denominator*.

    The raw percentage (0–100) is returned without any rounding.  For example,
    `calculate_percentage(1, 4)` returns `25.0`.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be a non-zero value.")
    return (numerator / denominator) * 100.0


def format_percentage(value: float, *, rounding: str = "nearest_int") -> str:
    """Format a raw percentage as a human-friendly string.

    Parameters
    ----------
    value : float
        Raw percentage value (e.g., 49.17).
    rounding : {"nearest_int", "one_decimal"}
        How to round the number before formatting.
        * "nearest_int"   – round to the closest integer (default).
        * "one_decimal"   – keep one decimal place.

    Returns
    -------
    str
        Formatted percentage, e.g., "49%" or "49.2%".
    """
    if rounding == "nearest_int":
        rounded = round(value)
        return f"{rounded}%"
    elif rounding == "one_decimal":
        rounded = round(value, 1)
        # Use fixed-point format to always show one decimal place.
        return f"{rounded:.1f}%"
    else:
        raise ValueError("Unsupported rounding mode: " + rounding)
