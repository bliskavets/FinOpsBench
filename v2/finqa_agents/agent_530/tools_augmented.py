"""
Augmented tool layer placed on top of the richer SQLite schema produced by
`synthetic_db_generator_augmented.py`.

The goal is to expose granular, human-readable utilities that an LLM agent can
compose in multiple steps.  Direct SQL is *not* exposed; each function hides the
join / filtering logic so that the agent must reason at the semantic level
("find the RSU instrument", then "pull the metric", then "compute growth").

Layout of the under-the-hood schema (for reference only – NOT visible to the
agent):
  • instruments(id, name)
  • instrument_year_values(instrument_id, year, metric, value)
  • year_metadata(year, cpi, gdp)          ← purely distractive information

All public functions are designed to be atomic, i.e. they accomplish a single
conceptual step.  This encourages multi-hop plans and makes the environment
richer.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # default location created by the generator

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed) --------------------------------------------
# ---------------------------------------------------------------------------

def _connect():
    """Return a fresh SQLite connection (auto-closes cursors on exit)."""
    return sqlite3.connect(DB_PATH)


def _fetchone(query: str, params: Tuple) -> Optional[sqlite3.Row]:
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetchall(query: str, params: Tuple) -> List[sqlite3.Row]:
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tool functions -----------------------------------------------------
# ---------------------------------------------------------------------------

def search_instruments(keyword: str) -> List[Tuple[int, str]]:
    """
    Search for instruments whose *name* contains the supplied *keyword*
    (case-insensitive).  Returns a list of tuples ``(instrument_id, name)``.

    Example
    =======
        >>> search_instruments("RSU")
        [(4, 'RSU – grant-date fair value per share')]
    """
    keyword_like = f"%{keyword.lower()}%"
    rows = _fetchall(
        "SELECT id, name FROM instruments WHERE LOWER(name) LIKE ? ORDER BY id;",
        (keyword_like,),
    )
    return [(int(r["id"]), str(r["name"])) for r in rows]


def list_available_metrics(instrument_id: int) -> List[str]:
    """
    Return a sorted list of metric names that are stored for the specified
    *instrument_id*.
    """
    rows = _fetchall(
        "SELECT DISTINCT metric FROM instrument_year_values WHERE instrument_id = ?;",
        (instrument_id,),
    )
    return sorted(str(r["metric"]) for r in rows)


def get_metric_value(instrument_id: int, year: int, metric: str) -> float:
    """
    Retrieve the numeric *value* for the given *(instrument_id, year, metric)*.
    Raises a ValueError if the triplet cannot be found.
    """
    row = _fetchone(
        """
        SELECT value FROM instrument_year_values
        WHERE instrument_id = ? AND year = ? AND metric = ?;
        """,
        (instrument_id, year, metric),
    )
    if row is None:
        raise ValueError(
            f"No entry found for instrument_id={instrument_id}, year={year}, metric='{metric}'."
        )
    return float(row["value"])


def calculate_percentage_growth(old_value: float, new_value: float, precision: int = 1) -> str:
    """
    Compute the percentage growth from *old_value* to *new_value* using the
    formula ``(new - old) / old × 100``.  The result is returned as a formatted
    string rounded to *precision* decimal places followed by the percent sign.

    Example
    =======
        >>> calculate_percentage_growth(40.13, 45.45)
        '13.3%'
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when computing growth rate.")
    rate = (new_value - old_value) / old_value * 100.0
    return f"{rate:.{precision}f}%"

# ---------------------------------------------------------------------------
# Distractor / supplementary tools  -----------------------------------------
# ---------------------------------------------------------------------------

def get_year_cpi(year: int) -> float:
    """
    Return the (synthetic) Consumer Price Index for *year*.  This information is
    *not directly needed* for the RSU growth-rate task but may be useful for
    other economic analyses.
    """
    row = _fetchone("SELECT cpi FROM year_metadata WHERE year = ?;", (year,))
    if row is None:
        raise ValueError(f"No CPI data for year {year}.")
    return float(row["cpi"])


def get_all_metrics_for_year(instrument_id: int, year: int) -> Dict[str, float]:
    """
    Return a dictionary mapping ``metric → value`` for the specified instrument
    and year.  Can be used when an agent prefers to pull the entire set of
    metrics and pick the one it needs.
    """
    rows = _fetchall(
        "SELECT metric, value FROM instrument_year_values WHERE instrument_id = ? AND year = ?;",
        (instrument_id, year),
    )
    return {str(r["metric"]): float(r["value"]) for r in rows}

# ---------------------------------------------------------------------------
# Export list of tools so that `agent.py` can register them automatically.
# ---------------------------------------------------------------------------

ALL_TOOLS = (
    search_instruments,
    list_available_metrics,
    get_metric_value,
    calculate_percentage_growth,
    # Distractors below -----------------------------------------------------
    get_year_cpi,
    get_all_metrics_for_year,
)