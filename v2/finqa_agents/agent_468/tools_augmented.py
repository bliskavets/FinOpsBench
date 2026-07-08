import sqlite3
from pathlib import Path
from typing import List

# Path to the augmented SQLite database (created by synthetic_db_generator_augmented.py)
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple):
    """Execute *query* with *params* and return the first column of the first row.
    Raises ValueError if no row is returned. This helper intentionally hides the
    underlying database details from the public tools.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Requested data not found in the database.")
    return row[0]

# ---------------------------------------------------------------------------
# Dimension-resolution tools (encourage multi-hop reasoning)
# ---------------------------------------------------------------------------

def get_metric_id(metric_name: str) -> int:
    """Return the *metric_id* associated with *metric_name*.

    Example metric names in the database include: "sour_pct", "sweet_pct",
    "ngl_pct", "operating_cost".
    """
    return int(_fetch_single_value(
        "SELECT metric_id FROM metric WHERE metric_name = ?", (metric_name,)
    ))


def get_region_id(region_name: str) -> int:
    """Return the *region_id* corresponding to a human-friendly *region_name*.
    Example region names: "US", "Canada", "Middle East", "Europe".
    """
    return int(_fetch_single_value(
        "SELECT region_id FROM region WHERE region_name = ?", (region_name,)
    ))


def get_year_id(fiscal_year: int) -> int:
    """Return the surrogate *year_id* for a given *fiscal_year* (e.g., 2012)."""
    return int(_fetch_single_value(
        "SELECT year_id FROM calendar_year WHERE fiscal_year = ?", (fiscal_year,)
    ))

# ---------------------------------------------------------------------------
# Fact-table access (requires IDs obtained via previous tools)
# ---------------------------------------------------------------------------

def get_production_metric_value(year_id: int, metric_id: int, region_id: int) -> int:
    """Retrieve the *value* stored in production_metric_val for the specific
    (year_id, metric_id, region_id) combination. The caller is expected to have
    already resolved these three IDs through separate tools, encouraging a
    multi-hop retrieval strategy.
    """
    return int(_fetch_single_value(
        """
        SELECT value
          FROM production_metric_val
         WHERE year_id   = ?
           AND metric_id = ?
           AND region_id = ?
        """,
        (year_id, metric_id, region_id),
    ))

# ---------------------------------------------------------------------------
# Basic arithmetic helper (generic and domain-agnostic)
# ---------------------------------------------------------------------------

def subtract(minuend: int, subtrahend: int) -> int:
    """Return *minuend – subtrahend* as an integer."""
    return minuend - subtrahend

# ---------------------------------------------------------------------------
# Discovery helpers (potentially distracting/noise for the agent)
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return all metric names present in the database (unordered)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT metric_name FROM metric")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def list_available_regions() -> List[str]:
    """Return all region names present in the database (unordered)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT region_name FROM region")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def list_available_years() -> List[int]:
    """Return all fiscal years present in the database (ascending order)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT fiscal_year FROM calendar_year ORDER BY fiscal_year")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years