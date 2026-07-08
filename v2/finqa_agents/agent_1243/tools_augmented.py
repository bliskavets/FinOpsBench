import sqlite3
from typing import List, Union, Tuple

"""
-------------------------------------------------------------------------------
tools_augmented.py
-------------------------------------------------------------------------------
A richer collection of helper-functions ("tools") that wrap the *augmented* 
synthetic_finance.db produced by synthetic_db_generator_augmented.py.  Raw SQL
is hidden from the agent – only the curated abstractions below are exposed.

Design goals
------------
1. Force the agent to perform **multiple hops**.
   • The agent must first discover which reporting year to analyse
     (latest available  2008).
   • Then retrieve two separate member-count figures for that year.
   • Finally compute the percentage.
2. Supply additional utilities / distractors so the search space is larger.
   The correct solution does *not* require every tool.
-------------------------------------------------------------------------------
"""

_DB_PATH = "synthetic_finance.db"   # default location of the augmented DB

# -----------------------------------------------------------------------------
# Internal helpers (not exported)
# -----------------------------------------------------------------------------

def _run_query(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a read-only SQL query and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# -----------------------------------------------------------------------------
# Public TOOLS (exposed to the agent)
# -----------------------------------------------------------------------------

def list_reporting_years() -> List[int]:
    """Return a sorted Python list of all distinct reporting years available in the database."""
    rows = _run_query("SELECT DISTINCT year FROM membership_counts;")
    return sorted(r[0] for r in rows)

def get_latest_reporting_year() -> int:
    """Return the *latest* year for which membership data is available (max(year))."""
    rows = _run_query("SELECT MAX(year) FROM membership_counts;")
    return rows[0][0]

def list_segments() -> List[str]:
    """Return all product segment names (e.g. 'commercial_medical')."""
    rows = _run_query("SELECT name FROM product_segment;")
    return [r[0] for r in rows]

def list_membership_types() -> List[str]:
    """Return all membership type names (e.g. 'fully_insured', 'aso')."""
    rows = _run_query("SELECT name FROM membership_type;")
    return [r[0] for r in rows]

def get_membership_count(membership_type: str, segment: str, year: int) -> int:
    """Return the member count for a given (membership_type, segment, year).

    Parameters
    ----------
    membership_type : str
        e.g. 'fully_insured', 'aso', 'total', etc.
    segment : str
        e.g. 'commercial_medical', 'smart_plans_consumer', etc.
    year : int
        Reporting year to query.
    """
    sql = (
        """
        SELECT mc.member_count
          FROM membership_counts mc
          JOIN membership_type  mt ON mt.id  = mc.membership_type_id
          JOIN product_segment  ps ON ps.id  = mc.segment_id
         WHERE mt.name = ?
           AND ps.name = ?
           AND mc.year = ?;
        """
    )
    rows = _run_query(sql, (membership_type, segment, year))
    if not rows:
        raise ValueError("No data found for the given combination.")
    return rows[0][0]

def get_total_membership_for_segment(segment: str, year: int) -> int:
    """Convenience wrapper – return the *total* membership count for a segment/year."""
    return get_membership_count("total", segment, year)

def calculate_percentage(part: Union[int, float], whole: Union[int, float], precision: int = 2) -> str:
    """Compute (part / whole)*100 and format as string with `precision` decimals, suffixed with '%'"""
    if whole == 0:
        raise ZeroDivisionError("'whole' must be non-zero to compute a percentage.")
    pct = part / whole * 100
    return f"{pct:.{precision}f}%"

# -----------------------------------------------------------------------------
# Additional distractor tools (not needed for the answer, but plausible)
# -----------------------------------------------------------------------------

def get_random_historical_count(membership_type: str) -> int:
    """Return an arbitrary historical membership count for the given membership_type.

    This is *not* guaranteed to be relevant for the main question – provided as
    noise / distraction.
    """
    sql = (
        """
        SELECT member_count
          FROM membership_counts mc
          JOIN membership_type mt ON mt.id = mc.membership_type_id
         WHERE mt.name = ?
         LIMIT 1;
        """
    )
    rows = _run_query(sql, (membership_type,))
    return rows[0][0] if rows else 0

__all__ = [
    "list_reporting_years",
    "get_latest_reporting_year",
    "list_segments",
    "list_membership_types",
    "get_membership_count",
    "get_total_membership_for_segment",
    "calculate_percentage",
    "get_random_historical_count",
]