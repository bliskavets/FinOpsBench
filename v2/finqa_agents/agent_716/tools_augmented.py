"""tools_augmented.py

High-level helper functions ("tools") that expose JUST ENOUGH information
from the augmented synthetic finance database for a language-model agent to
solve risk-analytics questions.  Direct SQL access is *not* permitted; every
public function below represents a safe abstraction over the underlying DB.

Design goals
------------
1. Multi-hop requirement – the agent must:
     a) discover the *metric_id* that corresponds to a human-readable metric
        name (e.g. "DVA Sensitivity"); then
     b) learn which *shift_bp* magnitudes are stored for that metric;
     c) finally query the *amount* for a concrete (year, shift_bp) pair.
2. Distraction – parallel/irrelevant tools and extra information are offered
   so that a naïve agent may take sub-optimal paths.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Dict, List, Union

# ---------------------------------------------------------------------------
# Internal helpers – *NOT* part of the public tool interface
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _require_db() -> None:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at '{_DB_PATH}'. Have you executed "
            "'synthetic_db_generator_augmented.py'?"
        )


def _run_query(sql: str, params: tuple = ()) -> List[sqlite3.Row]:
    _require_db()
    with sqlite3.connect(_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(sql, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools – these are the ONLY functions that an external agent sees.
# ---------------------------------------------------------------------------

def list_metric_types() -> List[str]:
    """Return every metric name available in the *metric_types* table."""
    rows = _run_query("SELECT name FROM metric_types ORDER BY name ASC")
    return [str(r["name"]) for r in rows]


def get_metric_id(metric_name: str) -> int:
    """Translate a human-readable *metric_name* into its numeric ID.

    Raises
    ------
    ValueError – if *metric_name* does not exist.
    """
    rows = _run_query(
        "SELECT id FROM metric_types WHERE name = ?", (metric_name,)
    )
    if not rows:
        raise ValueError(f"Metric '{metric_name}' not found in database.")
    return int(rows[0]["id"])


def list_shift_magnitudes(metric_id: Union[int, str]) -> List[int]:
    """For a given *metric_id* return all stored *shift_bp* magnitudes (in bps)."""
    rows = _run_query(
        "SELECT DISTINCT shift_bp FROM credit_curve_impacts WHERE metric_id = ? "
        "ORDER BY shift_bp ASC;",
        (int(metric_id),),
    )
    return [int(r["shift_bp"]) for r in rows]


def list_years_for_metric(metric_id: Union[int, str], shift_bp: int | None = None) -> List[int]:
    """Return every calendar year available for *metric_id*.

    If *shift_bp* is provided, filter results for that specific parallel shift.
    """
    if shift_bp is None:
        rows = _run_query(
            "SELECT DISTINCT year FROM credit_curve_impacts WHERE metric_id = ? "
            "ORDER BY year ASC;",
            (int(metric_id),),
        )
    else:
        rows = _run_query(
            "SELECT DISTINCT year FROM credit_curve_impacts WHERE metric_id = ? "
            "AND shift_bp = ? ORDER BY year ASC;",
            (int(metric_id), int(shift_bp)),
        )
    return [int(r["year"]) for r in rows]


def get_impact_amount(metric_id: Union[int, str], year: Union[int, str], shift_bp: int = 1) -> float:
    """Fetch the *amount* (in millions USD) for a single (year, shift, metric) tuple.

    Parameters
    ----------
    metric_id : int | str
        The numeric *metric_types.id* value.
    year : int | str
        Calendar year.
    shift_bp : int, default 1
        The size of the parallel credit-curve shift in basis points.
    """
    rows = _run_query(
        """
        SELECT amount FROM credit_curve_impacts
        WHERE metric_id = ? AND year = ? AND shift_bp = ?;
        """,
        (int(metric_id), int(year), int(shift_bp)),
    )
    if not rows:
        raise ValueError(
            f"No impact figure found for metric_id={metric_id}, year={year}, shift_bp={shift_bp}."
        )
    return float(rows[0]["amount"])

# ---------------------------------------------------------------------------
# Distractor / convenience helpers (they are visible to the agent but not
# required for the canonical solution). They inflate the action space.
# ---------------------------------------------------------------------------

def get_average_impact(metric_id: Union[int, str], shift_bp: int = 1) -> float:
    """Return the arithmetic mean of *amount* across *all* years for a metric.
    This tool is **not** required for the main task but exists as a distraction."""
    rows = _run_query(
        "SELECT AVG(amount) AS avg_amt FROM credit_curve_impacts "
        "WHERE metric_id = ? AND shift_bp = ?;",
        (int(metric_id), int(shift_bp)),
    )
    return float(rows[0]["avg_amt"])


def get_metric_description(metric_name: str) -> str:
    """Retrieve the long-form description of a metric (another benign distraction)."""
    rows = _run_query(
        "SELECT description FROM metric_types WHERE name = ?;", (metric_name,)
    )
    if not rows:
        raise ValueError(f"Metric '{metric_name}' not found.")
    return str(rows[0]["description"])


# ---------------------------------------------------------------------------
# Public export list – enables automatic tool discovery
# ---------------------------------------------------------------------------
__all__ = [
    # Core utilities (needed for the reference plan)
    "list_metric_types",
    "get_metric_id",
    "list_shift_magnitudes",
    "list_years_for_metric",
    "get_impact_amount",
    # Distractors / extras
    "get_average_impact",
    "get_metric_description",
]
