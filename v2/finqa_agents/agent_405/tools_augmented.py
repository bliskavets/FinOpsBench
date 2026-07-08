"""
Augmented toolset for querying the richer SQLite database produced by
`synthetic_db_generator_augmented.py`.

The schema is *relational* and *multi-year*, so these tools expose slightly
more granular operations than the original minimal tools.  An intelligent
agent will need to combine several of them (multi-hop) to reach the final
answer.  A few additional / distractor helpers are included to increase the
branching factor of the possible reasoning paths.

Key design considerations
-------------------------
1. No raw SQL exposure – each function has a narrow, well-documented
   capability.
2. Core path to the answer remains:
      – enumerate segments
      – pull leased + total sq-ft for **fiscal-year 2010**
      – aggregate
      – compute percentage
3. Extra helpers (e.g. owned-space queries, company-wide aggregates, average
   calculations) serve as plausible distractions but are *not* required by
   the reference solution implemented in `correct_plan_augmented.py`.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Sequence

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (not exposed to an agent)                                  #
###############################################################################

def _run_query(sql: str, params: Sequence | None = None):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params or [])
        return cur.fetchall()


def _get_metric_by_segment(metric: str, fiscal_year: int) -> Dict[str, float]:
    """Return a mapping {segment_name: metric_value} for the given year.

    Excludes segments whose *total* for the given year equals zero – those are
    considered inactive / irrelevant (e.g., distractor rows).
    """
    valid = {"owned", "leased", "government_owned", "total"}
    if metric not in valid:
        raise ValueError(f"Unsupported metric '{metric}'. Valid options: {valid}")

    sql = f"""
        SELECT bs.name, fs.{metric}
        FROM floor_space fs
        JOIN business_segment bs ON bs.id = fs.segment_id
        WHERE fs.fiscal_year = ? AND fs.total > 0
    """
    rows = _run_query(sql, (fiscal_year,))
    return {name: val for name, val in rows}

###############################################################################
# Public tools – these are what an LLM agent will have access to              #
###############################################################################

def list_fiscal_years() -> List[int]:
    """Return all distinct fiscal years present in the database (sorted)."""
    rows = _run_query("SELECT DISTINCT fiscal_year FROM floor_space ORDER BY fiscal_year")
    return [r[0] for r in rows]


def list_business_segments(include_empty: bool = False) -> List[str]:
    """List the names of business segments.

    If `include_empty` is False (default) we filter out segments that have a
    *total* of zero for **all** years (pure distractors).
    """
    if include_empty:
        rows = _run_query("SELECT name FROM business_segment ORDER BY name")
        return [r[0] for r in rows]

    sql = """
        SELECT bs.name
        FROM business_segment bs
        WHERE EXISTS (
            SELECT 1 FROM floor_space fs
            WHERE fs.segment_id = bs.id AND fs.total > 0
        )
        ORDER BY bs.name
    """
    rows = _run_query(sql)
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Metric-specific fetchers (per segment, per year)
# ---------------------------------------------------------------------------

def get_leased_floor_space_by_segment(year: int) -> Dict[str, float]:
    """Return {segment: leased_sq_ft} for the specified fiscal year."""
    return _get_metric_by_segment("leased", year)


def get_total_floor_space_by_segment(year: int) -> Dict[str, float]:
    """Return {segment: total_sq_ft} for the specified fiscal year."""
    return _get_metric_by_segment("total", year)

# Additional (potentially distracting) metric helpers

def get_owned_floor_space_by_segment(year: int) -> Dict[str, float]:
    """Return {segment: owned_sq_ft} for the given year (mostly irrelevant)."""
    return _get_metric_by_segment("owned", year)


def get_government_owned_space_by_segment(year: int) -> Dict[str, float]:
    """Return {segment: gov_owned_sq_ft} for the given year (rarely useful)."""
    return _get_metric_by_segment("government_owned", year)

# ---------------------------------------------------------------------------
# Aggregate / utility helpers
# ---------------------------------------------------------------------------

def aggregate_sum(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers (float)."""
    return float(sum(values))


def compute_percentage(numerator: float, denominator: float, rounded: bool = True) -> float:
    """Compute (numerator / denominator) * 100.

    By default, rounds to the nearest integer to mirror how 10-K filings
    generally present percentages.  Set `rounded=False` for more precision.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing percentage.")
    pct = (numerator / denominator) * 100.0
    return round(pct) if rounded else pct

# ---------------------------------------------------------------------------
# Company-wide aggregates (short-circuit helpers – not used by reference plan)
# ---------------------------------------------------------------------------

def get_companywide_leased_floor_space(year: int) -> float:
    """Return the *total* leased square-footage across all segments for a year."""
    leased_map = get_leased_floor_space_by_segment(year)
    return aggregate_sum(list(leased_map.values()))


def get_companywide_total_floor_space(year: int) -> float:
    """Return the *total* square-footage (all ownership types) across segments."""
    total_map = get_total_floor_space_by_segment(year)
    return aggregate_sum(list(total_map.values()))
