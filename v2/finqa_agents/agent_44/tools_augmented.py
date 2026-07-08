import sqlite3
from pathlib import Path
from typing import List, Optional

"""
-------------------------------------------------------------------------------
 Augmented Tools Layer
-------------------------------------------------------------------------------
These are the ONLY functions an agent will be able to call when reasoning over
our *augmented* synthetic SQLite database (generated via
`synthetic_db_generator_augmented.py`).

The functions purposely expose the underlying data in different granularities
so that an agent has to compose **multiple** calls to arrive at the final
answer.  A few distraction / trap utilities are also included – they surface
irrelevant regional information that is *not* needed to solve the question but
might look tempting.
-------------------------------------------------------------------------------
"""

DATABASE_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers – NOT exposed to the agent directly
# ---------------------------------------------------------------------------

def _ensure_db():
    if not DATABASE_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DATABASE_PATH.as_posix()}' not found. "
            "Generate it with synthetic_db_generator_augmented.py first."
        )


def _fetch_one(query: str, params: tuple) -> Optional[float]:
    _ensure_db()
    conn = sqlite3.connect(DATABASE_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    _ensure_db()
    conn = sqlite3.connect(DATABASE_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Core data-oriented tools (useful)
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a sorted list of calendar years contained in the database."""
    rows = _fetch_all("SELECT calendar_year FROM years ORDER BY calendar_year ASC;")
    return [r[0] for r in rows]


def get_asset_classes_by_top_category(top_category: str) -> List[str]:
    """Return asset-class names that belong to a given *top_category* (case-insensitive)."""
    rows = _fetch_all(
        """
        SELECT name FROM asset_classes
        WHERE lower(top_category) = lower(?)
        ORDER BY name;
        """,
        (top_category,),
    )
    return [r[0] for r in rows]


def get_average_aus(year: int, asset_class: str) -> float:
    """Return *average* assets-under-supervision (in billions) for a specific asset class and year."""
    value = _fetch_one(
        """
        SELECT av.avg_aus_bln
        FROM aus_values AS av
        JOIN years           y  ON y.year_id = av.year_id
        JOIN asset_classes   ac ON ac.asset_class_id = av.asset_class_id
        WHERE y.calendar_year = ? AND lower(ac.name) = lower(?)
        LIMIT 1;
        """,
        (year, asset_class),
    )
    if value is None:
        raise ValueError(f"No AUS value found for asset '{asset_class}' in year {year}.")
    return value


def get_total_long_term_aus(year: int) -> float:
    """Return the *total long-term* AUS figure for a given year.

    Internally this simply looks up the asset class named "total long-term".
    """
    return get_average_aus(year, "total long-term")

# ---------------------------------------------------------------------------
# Utility computation tool (agents *could* do math themselves, but this keeps
# the API symmetrical).  Not necessary but handy.
# ---------------------------------------------------------------------------

def compute_percentage(numerator: float, denominator: float, round_to: int = 0) -> str:
    """Compute a percentage and format it with a % sign (rounded)."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; percentage undefined.")
    pct = round((numerator / denominator) * 100, round_to)
    # remove trailing .0 if we rounded to an int
    if round_to == 0:
        pct = int(pct)
    return f"{pct}%"

# ---------------------------------------------------------------------------
# Distraction / trap tools (NOT needed to answer question)
# ---------------------------------------------------------------------------

def list_regions() -> List[str]:
    """List geographic regions for which AUS data exists (irrelevant for final answer)."""
    rows = _fetch_all("SELECT region_name FROM region_breakdown ORDER BY region_name;")
    return [r[0] for r in rows]


def get_regional_aus(year: int, region: str, asset_class: str) -> float:
    """Return fabricated regional AUS numbers (pure noise)."""
    value = _fetch_one(
        """
        SELECT ra.avg_aus_bln
        FROM regional_aus ra
        JOIN years y   ON y.year_id = ra.year_id
        JOIN asset_classes ac ON ac.asset_class_id = ra.asset_class_id
        JOIN region_breakdown rb ON rb.region_id = ra.region_id
        WHERE y.calendar_year = ? AND lower(rb.region_name) = lower(?) AND lower(ac.name) = lower(?)
        LIMIT 1;
        """,
        (year, region, asset_class),
    )
    if value is None:
        raise ValueError("No regional AUS found for provided inputs.")
    return value


def get_top_category_for_asset(asset_class: str) -> str:
    """Return the *top_category* for a given asset class – informational only."""
    cat = _fetch_one(
        "SELECT top_category FROM asset_classes WHERE lower(name) = lower(?) LIMIT 1;",
        (asset_class,),
    )
    if cat is None:
        raise ValueError(f"Unknown asset class '{asset_class}'.")
    return cat

# ---------------------------------------------------------------------------
# Export list for discovery
# ---------------------------------------------------------------------------
__all__ = [
    # Core tools
    "list_available_years",
    "get_asset_classes_by_top_category",
    "get_average_aus",
    "get_total_long_term_aus",
    "compute_percentage",
    # Distractions
    "list_regions",
    "get_regional_aus",
    "get_top_category_for_asset",
]
