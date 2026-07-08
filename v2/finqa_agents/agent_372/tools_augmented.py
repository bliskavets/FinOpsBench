import sqlite3
from typing import List, Optional, Union
import os

"""
Tools that operate on the augmented synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

The augmented DB introduces a star-schema with three tables:
  • dim_date          (date_id • date_iso • ...)
  • dim_instrument    (instrument_id • name • ...)
  • fact_impacts      (impact_id • instrument_id • date_id • metric_type • impact_millions)

To encourage multi-step reasoning, the tools deliberately expose only narrow,
low-level accessors that require the caller to chain several calls in order to
arrive at the final result (total fair-value impact as of 2006-05-28).

A few additional, non-essential helpers are provided as potential distractions.
"""

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as public tools)
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

def _fetchone(query: str, params: tuple = ()) -> Optional[tuple]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Core tools required to answer the target question
# ---------------------------------------------------------------------------

def get_date_id(date_iso: str) -> Optional[int]:
    """Return the surrogate *date_id* for a given ISO date (YYYY-MM-DD) or None."""
    row = _fetchone("SELECT date_id FROM dim_date WHERE date_iso = ?", (date_iso,))
    return row[0] if row else None


def list_instrument_ids_for_metric_on_date(date_id: int, metric_type: str = "fair_value") -> List[int]:
    """List instrument_ids that have the specified *metric_type* recorded on *date_id*."""
    rows = _fetchall(
        """
        SELECT DISTINCT instrument_id
          FROM fact_impacts
         WHERE date_id = ?
           AND metric_type = ?
        """,
        (date_id, metric_type),
    )
    return [r[0] for r in rows]


def get_instrument_name(instrument_id: int) -> Optional[str]:
    """Translate an *instrument_id* into the human-readable instrument *name*."""
    row = _fetchone(
        "SELECT name FROM dim_instrument WHERE instrument_id = ?", (instrument_id,)
    )
    return row[0] if row else None


def get_impact_value(instrument_id: int, date_id: int, metric_type: str = "fair_value") -> Optional[float]:
    """Return the impact value (in millions) for the given keys or None if absent."""
    row = _fetchone(
        """
        SELECT impact_millions
          FROM fact_impacts
         WHERE instrument_id = ?
           AND date_id = ?
           AND metric_type = ?
        """,
        (instrument_id, date_id, metric_type),
    )
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Supplementary / distraction tools (not needed for the correct plan)
# ---------------------------------------------------------------------------

def get_average_impact_by_category(category: str, fiscal_year: int, metric_type: str = "fair_value") -> Optional[float]:
    """
    Return the average impact for *all* instruments belonging to the supplied
    *category* during the specified *fiscal_year* (synthetic definition).
    """
    rows = _fetchall(
        """
        SELECT AVG(fi.impact_millions)
          FROM fact_impacts fi
          JOIN dim_instrument di ON di.instrument_id = fi.instrument_id
          JOIN dim_date dd ON dd.date_id = fi.date_id
         WHERE di.category = ?
           AND dd.fiscal_year = ?
           AND fi.metric_type = ?
        """,
        (category, fiscal_year, metric_type),
    )
    val = rows[0][0]
    return val if val is not None else None


def list_metric_types_for_instrument_on_date(instrument_id: int, date_id: int) -> List[str]:
    """Return all metric types recorded for an instrument on a particular date."""
    rows = _fetchall(
        """
        SELECT DISTINCT metric_type
          FROM fact_impacts
         WHERE instrument_id = ?
           AND date_id = ?
        """,
        (instrument_id, date_id),
    )
    return [r[0] for r in rows]


def get_random_instrument_id(active_only: bool = True) -> Optional[int]:
    """Return a random instrument_id (optionally only active ones). Pure distraction."""
    cond = "WHERE active_flag = 1" if active_only else ""
    row = _fetchone(
        f"SELECT instrument_id FROM dim_instrument {cond} ORDER BY RANDOM() LIMIT 1"
    )
    return row[0] if row else None
