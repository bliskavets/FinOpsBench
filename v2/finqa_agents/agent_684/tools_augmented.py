import sqlite3
from typing import List, Tuple
from pathlib import Path

"""
Augmented tools exposing controlled access to the synthetic_finance.db database.
All helpers operate on read-only abstractions so that an agent cannot execute
arbitrary SQL but must rely on the curated interface.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (PRIVATE – not exposed to the agent)
# ---------------------------------------------------------------------------

def _ensure_db_exists():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file {DB_PATH} does not exist. Run the appropriate "
            f"synthetic_db_generator_augmented.py script first."
        )


def _fetchone(query: str, params: Tuple):
    _ensure_db_exists()
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows with supplied parameters.")
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tool set (EXPOSED TO THE AGENT)
# ---------------------------------------------------------------------------

def list_all_regions() -> List[str]:
    """Return the list of region names known to the Industrial Packaging schema."""
    _ensure_db_exists()
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute("SELECT region_name FROM regions ORDER BY region_name ASC;")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_region_id(region_name: str) -> int:
    """Resolve a case-insensitive region name into its internal numeric ID."""
    query = "SELECT region_id FROM regions WHERE LOWER(region_name) = LOWER(?);"
    return int(_fetchone(query, (region_name,)))


def get_monthly_industrial_packaging_sales(year: int, region_id: int) -> List[float]:
    """Return a 12-element list with monthly Industrial Packaging sales values (in millions USD)."""
    _ensure_db_exists()
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            """
            SELECT month, sales_million
            FROM industrial_packaging_monthly_sales
            WHERE year = ? AND region_id = ?
            ORDER BY month ASC;
            """,
            (year, region_id),
        )
        rows = cur.fetchall()
        if not rows:
            raise ValueError("No monthly data found for the supplied year / region_id combination.")
        # Ensure we return a list sorted from month 1 ➜ 12
        month_to_val = {m: v for m, v in rows}
        return [float(month_to_val.get(m, 0.0)) for m in range(1, 13)]
    finally:
        conn.close()


def get_total_industrial_packaging_sales(year: int) -> float:
    """Retrieve total Industrial Packaging sales for *year* (in billions USD)."""
    query = "SELECT total_sales_billion FROM industrial_packaging_total_sales WHERE year = ?;"
    return float(_fetchone(query, (year,)))


def list_years_with_total_sales() -> List[int]:
    """Return all years for which total Industrial Packaging sales are recorded."""
    _ensure_db_exists()
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute("SELECT year FROM industrial_packaging_total_sales ORDER BY year ASC;")
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()


def get_region_yearly_industrial_packaging_sales(year: int, region_id: int) -> float:
    """Retrieve the yearly Industrial Packaging sales for a specific region (in billions USD)."""
    query = (
        "SELECT sales_billion FROM industrial_packaging_region_sales "
        "WHERE year = ? AND region_id = ?;"
    )
    return float(_fetchone(query, (year, region_id)))


def get_other_segment_sales(year: int, segment: str) -> float:
    """Return sales (in billions USD) for *segment* in *year* – unrelated to the main task.
    Useful decoy so that an agent must choose the correct tool chain.
    """
    query = (
        "SELECT sales_billion FROM other_segment_sales "
        "WHERE year = ? AND LOWER(segment) = LOWER(?);"
    )
    return float(_fetchone(query, (year, segment)))


__all__ = [
    "list_all_regions",
    "get_region_id",
    "get_monthly_industrial_packaging_sales",
    "get_total_industrial_packaging_sales",
    "list_years_with_total_sales",
    "get_region_yearly_industrial_packaging_sales",
    "get_other_segment_sales",
]
