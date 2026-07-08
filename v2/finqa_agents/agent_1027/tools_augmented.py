import sqlite3
from statistics import mean
from typing import List, Tuple, Optional, Dict

"""
A richer set of high-level helper functions (“tools”) that sit on top of the
augmented synthetic database produced by `synthetic_db_generator_augmented.py`.
Each public function represents a *single tool call* available to an agentic
LLM.  Tools are intentionally granular: in order to reach the final answer the
agent will have to combine multiple of them (multi-hop reasoning).

The database contains several tables, but only a subset is actually useful for
answering the target question about Mortgage-Servicing-Rights (MSR) fair
values.  Other tools expose distractor information to increase the search
space for the agent.
"""

###############################################################################
# Internal helpers (NOT exposed as tools)
###############################################################################

_DB_PATH: str = "synthetic_finance.db"


def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

###############################################################################
# Public tools (exported functions)
###############################################################################

# ---------------------------------------------------------------------------
# TOOLS – MSR-specific
# ---------------------------------------------------------------------------

def list_years_with_quarterly_msr_data() -> List[int]:
    """Return a sorted list of calendar years for which *any* quarterly MSR
    fair-value data exists in the database."""
    rows = _fetch_all(
        "SELECT DISTINCT year FROM msr_fair_values_quarterly ORDER BY year ASC;"
    )
    return [row[0] for row in rows]


def list_quarters_available_for_year(year: int) -> List[int]:
    """Given a *year*, enumerate which fiscal quarters (1-4) have MSR data."""
    rows = _fetch_all(
        "SELECT quarter FROM msr_fair_values_quarterly WHERE year = ? ORDER BY quarter ASC;",
        (year,),
    )
    return [row[0] for row in rows]


def get_quarterly_msr_value(year: int, quarter: int) -> float:
    """Retrieve the MSR fair value (millions) for a specific *year* and *quarter*.

    Raises:
        ValueError – if no record exists for the supplied (year, quarter).
    """
    row = _fetch_one(
        "SELECT fair_value_millions FROM msr_fair_values_quarterly WHERE year = ? AND quarter = ?;",
        (year, quarter),
    )
    if row is None:
        raise ValueError(f"No MSR fair-value entry for year {year} Q{quarter}.")
    return row[0]


def get_year_end_msr_value(year: int) -> float:
    """Convenience wrapper that returns the *year-end* (Q4) MSR fair value.

    This simply calls `get_quarterly_msr_value(year, 4)` under the hood.
    """
    return get_quarterly_msr_value(year, 4)

# ---------------------------------------------------------------------------
# TOOLS – Generic maths helpers
# ---------------------------------------------------------------------------

def calculate_average(numbers: List[float]) -> float:
    """Compute the arithmetic mean of the provided numeric sequence."""
    if not numbers:
        raise ValueError("Cannot calculate average of an empty list.")
    return mean(numbers)

# ---------------------------------------------------------------------------
# TOOLS – Distractors (still perfectly valid, just unnecessary)
# ---------------------------------------------------------------------------


def get_interest_rate_curve(date: str) -> List[Tuple[int, float]]:
    """Return the interest-rate curve for a particular reporting *date*.

    The result is a list of `(tenor_years, rate_percent)` tuples sorted by tenor.
    Useful for rate-sensitive valuation work, but irrelevant to the target
    question.  Included to entice superficial agents into extra work.
    """
    rows = _fetch_all(
        "SELECT tenor_years, rate_percent FROM interest_rate_curves WHERE curve_date = ? ORDER BY tenor_years ASC;",
        (date,),
    )
    return rows


def list_msr_hedge_position_years() -> List[int]:
    """Return the years for which we have recorded MSR hedge positions."""
    rows = _fetch_all(
        "SELECT DISTINCT year FROM msr_hedge_positions ORDER BY year ASC;"
    )
    return [row[0] for row in rows]


def get_total_hedge_pnl_for_year(year: int) -> float:
    """Aggregate the *profit-and-loss* (PNL) across all MSR hedge positions for a given year."""
    row = _fetch_one(
        "SELECT SUM(pnl_millions) FROM msr_hedge_positions WHERE year = ?;",
        (year,),
    )
    return row[0] or 0.0

###############################################################################
# __all__ – enumerate what should be importable via `from tools_augmented import *`
###############################################################################

__all__ = [
    # Core MSR information
    "list_years_with_quarterly_msr_data",
    "list_quarters_available_for_year",
    "get_quarterly_msr_value",
    "get_year_end_msr_value",
    # Math helper
    "calculate_average",
    # Distractors
    "get_interest_rate_curve",
    "list_msr_hedge_position_years",
    "get_total_hedge_pnl_for_year",
]