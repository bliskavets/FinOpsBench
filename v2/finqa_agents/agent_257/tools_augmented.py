"""tools_augmented.py
Extended toolset for the *augmented* synthetic finance database.

The database schema (see `synthetic_db_generator_augmented.py`) is more
normalised than the basic version and introduces the following tables:

    segments(id,  name,  region_code)
    years(id,     year,  notes)
    metric_types(id, code, description)          -- "DA", "CAPEX", ...
    segment_metrics(
        id,
        segment_id    REFERENCES segments(id),
        year_id       REFERENCES years(id),
        metric_type   REFERENCES metric_types(id),
        amount_mm     REAL
    )

To reach the final answer an agent must typically perform several hops,
for example:
    1) Resolve the textual segment name ("americas") → *segment_id*
    2) Resolve the fiscal year (2008)              → *year_id*
    3) Resolve the metric code ("DA")              → *metric_type_id*
    4) Query `segment_metrics` with those three IDs to retrieve the amount.

This module purposefully exposes **granular** helper functions (look-ups &
low-level queries) instead of a single high-level convenience call so that
multi-step reasoning is enforced.
"""

from __future__ import annotations

import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import List

###############################################################################
# Internal helpers
###############################################################################

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


@lru_cache(maxsize=1)
def _get_conn() -> sqlite3.Connection:
    """Return *cached* connection to the augmented synthetic database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{_DB_PATH}'. Has it been generated?"
        )
    conn = sqlite3.connect(str(_DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


###############################################################################
# Public tools (available to the agent)
###############################################################################

# ---------------------------------------------------------------------------
# 1) Reference-table ID look-ups
# ---------------------------------------------------------------------------

def lookup_segment_id(name: str) -> int:
    """Return the internal *segment_id* that corresponds to *name*.

    Parameters
    ----------
    name : str
        Human-readable segment name (case-insensitive exact match required).
    """
    conn = _get_conn()
    row = conn.execute(
        "SELECT id FROM segments WHERE lower(name) = lower(?)", (name,)  # type: ignore[arg-type]
    ).fetchone()
    if row is None:
        raise ValueError(f"Unknown segment name: {name}")
    return int(row["id"])


def lookup_year_id(year: int) -> int:
    """Return the row id in table *years* for a given fiscal year."""
    conn = _get_conn()
    row = conn.execute("SELECT id FROM years WHERE year = ?", (year,)).fetchone()
    if row is None:
        raise ValueError(f"Year {year} not present in reference table.")
    return int(row["id"])


def lookup_metric_type_id(code: str) -> int:
    """Return the metric_type id (e.g. "DA", "CAPEX")."""
    conn = _get_conn()
    row = conn.execute(
        "SELECT id FROM metric_types WHERE upper(code) = upper(?)", (code,)
    ).fetchone()
    if row is None:
        raise ValueError(f"Metric type '{code}' not found.")
    return int(row["id"])

# ---------------------------------------------------------------------------
# 2) Metric queries (low-level)
# ---------------------------------------------------------------------------

def get_metric_amount(segment_id: int, year_id: int, metric_type_id: int) -> float:
    """Return the *amount_mm* for a specific (segment, year, metric) triple."""
    conn = _get_conn()
    row = conn.execute(
        """
        SELECT amount_mm
          FROM segment_metrics
         WHERE segment_id  = ?
           AND year_id     = ?
           AND metric_type = ?
        """,
        (segment_id, year_id, metric_type_id),
    ).fetchone()
    if row is None:
        raise ValueError("Requested metric combination not found in the database.")
    return float(row["amount_mm"])


def sum_metric_amounts(segment_ids: List[int], year_id: int, metric_type_id: int) -> float:
    """Return the *sum* of metric amounts for several segments in a given year."""
    if not segment_ids:
        raise ValueError("'segment_ids' must not be empty.")

    placeholders = ",".join(["?"] * len(segment_ids))
    params = segment_ids + [year_id, metric_type_id]
    conn = _get_conn()
    row = conn.execute(
        f"""
        SELECT SUM(amount_mm) AS total
          FROM segment_metrics
         WHERE segment_id IN ({placeholders})
           AND year_id     = ?
           AND metric_type = ?
        """,
        params,
    ).fetchone()
    if row is None or row["total"] is None:
        raise ValueError("No data found for the requested aggregation.")
    return float(row["total"])

# ---------------------------------------------------------------------------
# 3) Convenience / distractor helpers
# ---------------------------------------------------------------------------

def list_all_segments() -> List[str]:
    """Return the list of all segment *names* available in the dataset."""
    conn = _get_conn()
    return [r[0] for r in conn.execute("SELECT name FROM segments ORDER BY name")]


def get_capex_amount(segment_name: str, year: int) -> float:
    """Distractor tool – fetch CAPEX instead of DA (may mislead the agent)."""
    seg_id = lookup_segment_id(segment_name)
    yr_id = lookup_year_id(year)
    capex_id = lookup_metric_type_id("CAPEX")
    return get_metric_amount(seg_id, yr_id, capex_id)
