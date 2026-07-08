import sqlite3
from typing import List, Tuple, Union, Dict

"""
A richer abstraction layer built on top of the *augmented* synthetic_finance.db.
All functions are intentionally small-grained so that an agent has to combine
several calls (multiple hops) to obtain the numbers needed for the final
percentage calculation.

Only one path finally leads to the correct answer, yet a handful of additional
utility helpers are exposed to increase the surface area and potential
confusion for an LLM agent.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Run SELECT and fetchall with automatic connection handling."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: tuple = ()) -> tuple:
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("Query returned no rows – params: %s" % (params,))
    return rows[0]

# ---------------------------------------------------------------------------
# Segment-level discovery helpers
# ---------------------------------------------------------------------------

def list_all_segment_names() -> List[str]:
    """Returns the names of *all* corporate segments present in the DB."""
    rows = _fetchall("SELECT name FROM segments ORDER BY name")
    return [r[0] for r in rows]


def search_segment_by_keyword(keyword: str) -> List[Tuple[int, str]]:
    """Return (id, name) pairs for segments whose name ILIKE %keyword%."""
    rows = _fetchall("SELECT id, name FROM segments WHERE LOWER(name) LIKE ?",
                     (f"%{keyword.lower()}%",))
    return rows


def get_segment_id(segment_name: str) -> int:
    """Return the numeric segment id for an exact name match (case-insensitive)."""
    row = _fetchone("SELECT id FROM segments WHERE LOWER(name) = ?",
                    (segment_name.lower(),))
    return int(row[0])

# ---------------------------------------------------------------------------
# Segment sales data
# ---------------------------------------------------------------------------

def get_segment_sales(segment_id: int, year: int) -> float:
    """Returns the sales (in millions USD) for the given segment & year."""
    row = _fetchone(
        "SELECT sales_millions FROM segment_year_sales WHERE segment_id = ? AND year = ?",
        (segment_id, year),
    )
    return float(row[0])

# ---------------------------------------------------------------------------
# Business-unit level helpers
# ---------------------------------------------------------------------------

def list_business_units_in_segment(segment_id: int) -> List[Tuple[int, str]]:
    """Returns (id, name) for every business unit that belongs to `segment_id`."""
    return _fetchall(
        "SELECT id, name FROM business_units WHERE segment_id = ? ORDER BY name",
        (segment_id,),
    )


def get_business_unit_id(segment_id: int, unit_name: str) -> int:
    """Return the id of a unit with given `unit_name` *inside* `segment_id`."""
    row = _fetchone(
        "SELECT id FROM business_units WHERE segment_id = ? AND LOWER(name) = ?",
        (segment_id, unit_name.lower()),
    )
    return int(row[0])


def get_business_unit_sales(business_unit_id: int, year: int) -> float:
    """Sales (in millions USD) of a single business unit for `year`."""
    row = _fetchone(
        "SELECT sales_millions FROM business_unit_year_sales WHERE business_unit_id = ? AND year = ?",
        (business_unit_id, year),
    )
    return float(row[0])

# ---------------------------------------------------------------------------
# Generic math utilities (can be re-used by an agent)
# ---------------------------------------------------------------------------

def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float]) -> str:
    """Round( (numerator / denominator)*100 ) with trailing percent sign."""
    if denominator == 0:
        raise ValueError("Denominator must be non-zero for percentage calc.")
    return f"{round((numerator / denominator) * 100)}%"

# ---------------------------------------------------------------------------
# Distraction / auxiliary helpers (not needed for final answer) -------------
# ---------------------------------------------------------------------------

def segment_average_sales_over_years(segment_id: int) -> float:
    """Returns the historical average sales for a segment (noise helper)."""
    row = _fetchone(
        "SELECT AVG(sales_millions) FROM segment_year_sales WHERE segment_id = ?",
        (segment_id,),
    )
    return float(row[0])


def list_years_with_segment_sales_above(segment_id: int, threshold: float) -> List[int]:
    """All years where the segment exceeded a certain sales threshold (noise)."""
    rows = _fetchall(
        "SELECT year FROM segment_year_sales WHERE segment_id = ? AND sales_millions > ?",
        (segment_id, threshold),
    )
    return [int(r[0]) for r in rows]
