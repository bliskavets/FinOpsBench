"""tools_augmented.py
================================================================================
A richer toolbox that sits on top of the *augmented* synthetic_finance.db created
by `synthetic_db_generator_augmented.py`.

Design goals
------------
1.  Multi-hop reasoning – no single call reveals the final answer.  An agent has
    to assemble partial results (e.g. per-security impacts → yearly totals →
    multi-year list → average → truncation).
2.  Mild distraction – a few helper functions expose data that are *not* needed
    for the task (weighted-average share counts) so that the search space is
    less obvious.
3.  Human-readable names & docstrings – so that a language model can decide how
    to combine the tools.

All numeric values are in *millions of shares* unless explicitly stated.
"""
from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Tuple

__all__ = [
    # discovery helpers
    "list_all_security_types",
    "list_years_with_impact_data",

    # granular data access
    "fetch_dilutive_effect",
    "get_effects_for_security_over_range",

    # aggregation helpers
    "total_effect_for_year",
    "list_yearly_total_effects",
    "compute_average",
    "truncate_to_two_decimals",

    # deliberately irrelevant (distractor) helpers
    "get_weighted_average_shares",
    "list_weighted_averages_over_range",
]

# ---------------------------------------------------------------------------
# Low-level DB plumbing
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper to execute a read-only SQL query and fetch *all* rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Discovery helpers
# ---------------------------------------------------------------------------

def list_all_security_types() -> List[str]:
    """Return all security types that might have dilutive impact (e.g., 'RSU')."""
    rows = _run_query("SELECT security_type FROM security_types ORDER BY security_type")
    return [r[0] for r in rows]


def list_years_with_impact_data() -> List[int]:
    """Return the sorted list of distinct years for which we have any impact data."""
    rows = _run_query("SELECT DISTINCT year FROM dilutive_security_impacts ORDER BY year")
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Fine-grained data access
# ---------------------------------------------------------------------------

def fetch_dilutive_effect(year: int, security_type: str) -> float:
    """Return the dilutive effect for a single (year, security_type) pair."""
    rows = _run_query(
        """
        SELECT effect FROM dilutive_security_impacts
        WHERE year = ? AND security_type = ?
        """,
        (year, security_type),
    )
    if not rows:
        raise ValueError(f"No impact data for year {year} / security '{security_type}'")
    return rows[0][0]


def get_effects_for_security_over_range(
    security_type: str, start_year: int, end_year: int
) -> List[float]:
    """Return a list of effects for a given security across an inclusive year range."""
    rows = _run_query(
        """
        SELECT year, effect FROM dilutive_security_impacts
        WHERE security_type = ? AND year BETWEEN ? AND ?
        ORDER BY year
        """,
        (security_type, start_year, end_year),
    )
    expected_years = list(range(start_year, end_year + 1))
    if len(rows) != len(expected_years):
        missing = set(expected_years) - {y for y, _ in rows}
        raise ValueError(f"Missing {security_type} data for years: {sorted(missing)}")
    return [effect for _, effect in rows]

# ---------------------------------------------------------------------------
# Aggregation helpers
# ---------------------------------------------------------------------------

def total_effect_for_year(year: int) -> float:
    """Sum dilutive effects across *all* security types for a given year."""
    rows = _run_query(
        """SELECT SUM(effect) FROM dilutive_security_impacts WHERE year = ?""", (year,)
    )
    return rows[0][0] or 0.0


def list_yearly_total_effects(start_year: int, end_year: int) -> List[float]:
    """Return yearly totals for each year in the inclusive range [start_year, end_year]."""
    totals: List[float] = []
    for yr in range(start_year, end_year + 1):
        totals.append(total_effect_for_year(yr))
    return totals


def compute_average(values: List[float]) -> float:
    """Compute the arithmetic mean of a list. Raises if the list is empty."""
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(values) / len(values)


def truncate_to_two_decimals(value: float) -> float:
    """Truncate (NOT round!) a float to two decimal places."""
    return int(value * 100) / 100.0

# ---------------------------------------------------------------------------
# Distractor / supplementary helpers
# ---------------------------------------------------------------------------

def get_weighted_average_shares(year: int) -> Tuple[float, float]:
    """Return (basic, diluted) weighted-average share counts for the given year."""
    rows = _run_query(
        "SELECT basic, diluted FROM weighted_average_shares WHERE year = ?", (year,)
    )
    if not rows:
        raise ValueError(f"No share-count data for year {year}")
    return rows[0]  # (basic, diluted)


def list_weighted_averages_over_range(start_year: int, end_year: int) -> Dict[int, Tuple[float, float]]:
    """Return a mapping year → (basic, diluted) share counts for an inclusive range."""
    rows = _run_query(
        """
        SELECT year, basic, diluted FROM weighted_average_shares
        WHERE year BETWEEN ? AND ? ORDER BY year
        """,
        (start_year, end_year),
    )
    return {year: (basic, diluted) for year, basic, diluted in rows}
