import sqlite3
import os
from typing import List, Tuple, Optional

"""
High-level tool abstractions built on top of the *augmented* synthetic_finance.db
schema.  The raw schema is intentionally normalized so that the agent must rely
on multiple helper functions (tools) to obtain the final answer.

Schema recap (see synthetic_db_generator_augmented.py):
    measurement_units(unit_id, unit_name, multiplier)
    products(product_id, product_name, category)
    product_volumes(product_id, year, volume, unit_id)

The tools below purposely hide SQL details from the agent while still
exposing enough functionality to retrieve the necessary information in a
multi-step fashion.
"""

# ---------------------------------------------------------------------------
# Helper – locate DB path (same logic as in the non-augmented tools module)
# ---------------------------------------------------------------------------

def _get_db_path() -> str:
    """Return absolute path of the SQLite DB (environment variable override)."""
    return os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Product-level discovery tools
# ---------------------------------------------------------------------------

def list_products_by_category(category: str) -> List[Tuple[int, str]]:
    """Return a list of (product_id, product_name) that belong to *category*."""
    conn = sqlite3.connect(_get_db_path())
    try:
        cur = conn.execute(
            "SELECT product_id, product_name FROM products WHERE LOWER(category)=LOWER(?)",
            (category,),
        )
        return [(int(pid), name) for pid, name in cur.fetchall()]
    finally:
        conn.close()


def find_product_ids_by_keyword(keyword: str) -> List[int]:
    """Return product_id(s) whose *product_name* contains the *keyword* (case-insensitive)."""
    conn = sqlite3.connect(_get_db_path())
    try:
        cur = conn.execute(
            "SELECT product_id FROM products WHERE LOWER(product_name) LIKE ?",
            (f"%{keyword.lower()}%",),
        )
        return [int(row[0]) for row in cur.fetchall()]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Unit helpers
# ---------------------------------------------------------------------------

def get_measurement_unit_for_product(product_id: int) -> Optional[str]:
    """Return the textual *unit_name* used to store volumes for *product_id*."""
    conn = sqlite3.connect(_get_db_path())
    try:
        cur = conn.execute(
            """
            SELECT mu.unit_name
            FROM product_volumes pv
            JOIN measurement_units mu USING(unit_id)
            WHERE pv.product_id = ?
            LIMIT 1
            """,
            (product_id,),
        )
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Yearly volume accessors
# ---------------------------------------------------------------------------

def get_yearly_volume(product_id: int, year: int) -> Optional[float]:
    """Return the *volume* value for a given (product_id, year) pair."""
    conn = sqlite3.connect(_get_db_path())
    try:
        cur = conn.execute(
            "SELECT volume FROM product_volumes WHERE product_id=? AND year=?",
            (product_id, year),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Generic numerical utilities – deliberately exposed as separate tools so the
# agent has to chain calls instead of performing arithmetic internally.
# ---------------------------------------------------------------------------

def compute_difference(value_a: float, value_b: float, *, decimal_places: int = 2) -> float:
    """Return *|value_a − value_b|* rounded to the specified precision."""
    return round(abs(value_a - value_b), decimal_places)


def extract_fractional_component(number: float, *, decimal_places: int = 1) -> float:
    """Return only the fractional part of *number* (e.g., 1.8 → 0.8)."""
    fractional = abs(number) - int(abs(number))
    return round(fractional, decimal_places)

# ---------------------------------------------------------------------------
# Distractor / diagnostic tool (not needed for the correct plan but provided
# to mislead poorly-reasoning agents).
# ---------------------------------------------------------------------------

def get_random_yearly_volume(product_id: int) -> Optional[float]:
    """Return volume for a random year (primarily a distractor)."""
    import random
    conn = sqlite3.connect(_get_db_path())
    try:
        cur = conn.execute(
            "SELECT volume FROM product_volumes WHERE product_id=?",
            (product_id,),
        )
        rows = [float(r[0]) for r in cur.fetchall()]
        return None if not rows else random.choice(rows)
    finally:
        conn.close()
