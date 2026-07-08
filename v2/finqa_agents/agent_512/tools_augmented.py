"""tools_augmented.py
--------------------------------------------------
Public tool definitions that operate on the *augmented* synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.

The schema (recap):
    categories(id, name)
    tax_rates(id, category_id, year, base_percentage)
    rate_adjustments(id, rate_id, adj_type, value)

In the augmented world, the *effective* percentage for a category & year is:
        base_percentage + Σ(adjustments.value)

Instead of providing a single direct call that returns the effective value, we
expose smaller-grain primitives so that an agent has to compose them—creating a
multi-hop reasoning path.
"""

from __future__ import annotations

import sqlite3
from typing import List, Union

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_conn(db_path: str = DB_PATH) -> sqlite3.Connection:  # pragma: no cover
    return sqlite3.connect(db_path)


def _fetchone(query: str, params: tuple, db_path: str = DB_PATH):
    conn = _get_conn(db_path)
    try:
        cur = conn.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _fetchall(query: str, params: tuple, db_path: str = DB_PATH):
    conn = _get_conn(db_path)
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Publicly exposed tools
# ---------------------------------------------------------------------------


def get_category_id(category_name: str, db_path: str = DB_PATH) -> int:
    """Return the *id* associated with a given category name (case-insensitive)."""
    row = _fetchone(
        "SELECT id FROM categories WHERE LOWER(name) = LOWER(?)", (category_name,), db_path
    )
    if row is None:
        raise ValueError(f"Unknown category: {category_name}")
    return int(row[0])


def list_available_years(category_name: str, db_path: str = DB_PATH) -> List[int]:
    """List all years for which we have *base* tax-rate data for a category."""
    cat_id = get_category_id(category_name, db_path)
    rows = _fetchall(
        "SELECT DISTINCT year FROM tax_rates WHERE category_id = ? ORDER BY year", (cat_id,), db_path
    )
    return [int(r[0]) for r in rows]


def get_base_percentage(category_name: str, year: int, db_path: str = DB_PATH) -> float:
    """Fetch the *base* percentage (before adjustments) for a category/year."""
    cat_id = get_category_id(category_name, db_path)
    row = _fetchone(
        "SELECT base_percentage FROM tax_rates WHERE category_id = ? AND year = ?",
        (cat_id, year),
        db_path,
    )
    if row is None:
        raise ValueError(f"No base percentage for {category_name!r} in {year}")
    return float(row[0])


def get_adjustments(category_name: str, year: int, db_path: str = DB_PATH) -> List[float]:
    """Return the *list* of adjustment values (can be empty) for a category/year."""
    cat_id = get_category_id(category_name, db_path)
    rows = _fetchall(
        """
        SELECT ra.value
        FROM rate_adjustments ra
        JOIN tax_rates tr ON ra.rate_id = tr.id
        WHERE tr.category_id = ? AND tr.year = ?
        """,
        (cat_id, year),
        db_path,
    )
    return [float(r[0]) for r in rows]


def sum_numbers(values: List[Union[int, float]]) -> float:
    """Utility: return the arithmetic sum of a list of numbers."""
    return float(sum(values))


def compute_percentage_change(old_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Compute the *percentage* change from old_value → new_value."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero baseline.")
    return (float(new_value) - float(old_value)) / float(old_value) * 100.0


def format_as_percent(value: float, decimals: int = 1) -> str:
    """Format a float as a percentage string (e.g. -43.6%)."""
    return f"{value:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Convenience wrappers (potential shortcuts / distractors)
# ---------------------------------------------------------------------------

def get_effective_percentage(category_name: str, year: int, db_path: str = DB_PATH) -> float:
    """Return *base + adjustments* in a single hop.  This is provided as a
    convenience but an agent might choose to piece things together via the
    smaller primitives above.
    """
    base = get_base_percentage(category_name, year, db_path)
    adj_total = sum_numbers(get_adjustments(category_name, year, db_path))
    return base + adj_total


# An intentionally irrelevant tool to add noise

def get_environmental_tax_credit_impact(year: int, db_path: str = DB_PATH) -> float:
    """Return the environmental tax credit impact for a given year (random data)."""
    return get_effective_percentage("environmental tax credit impact", year, db_path)
