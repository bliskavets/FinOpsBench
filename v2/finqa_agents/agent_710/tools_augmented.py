"""tools_augmented.py

Augmented abstraction layer on top of the *augmented* SQLite database produced by
`synthetic_db_generator_augmented.py`.

It purposefully exposes higher-level, business-semantics utilities instead of
raw SQL access so that an agent must chain several tools to ultimately obtain
the requested percentage for 2013.

All monetary amounts are expressed **in millions of USD** and returned as
Python `float`s.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import math

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _query_one(sql: str, params: Tuple) -> Optional[float]:
    """Return the first column of the first row for the given query or None."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        return None if row is None else row[0]


def _query_all(sql: str, params: Tuple) -> List[Tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools – these are visible for the agent
# ---------------------------------------------------------------------------

def get_gaap_nonoperating_income(year: int) -> float:
    """Return BlackRock's non-operating income (expense) on a GAAP basis for the given fiscal year."""
    val = _query_one("SELECT value FROM gaap_nonoperating_income WHERE year = ?", (year,))
    if val is None:
        raise ValueError(f"GAAP non-operating income for {year} not found.")
    return float(val)


def list_nci_impacts(year: int) -> List[Dict[str, float]]:
    """Return a list of dicts with individual Net Income attributable to NCI impacts for the year.

    Example return value for 2013:
        [
            {"impact_name": "ordinary_share", "value": 19.0},
            {"impact_name": "special_units", "value": -3.2}
        ]
    """
    rows = _query_all(
        "SELECT impact_name, value FROM nci_impacts WHERE year = ?",
        (year,),
    )
    return [{"impact_name": r[0], "value": r[1]} for r in rows]


def list_nonoperating_adjustments(year: int, category: str | None = None) -> List[Dict[str, float]]:
    """Return adjustments applied to derive the *as-adjusted* non-operating income figure.

    If `category` is provided, the list will be filtered by that category.
    """
    if category:
        rows = _query_all(
            "SELECT adj_name, value, category FROM nonoperating_adjustments WHERE year = ? AND category = ?",
            (year, category),
        )
    else:
        rows = _query_all(
            "SELECT adj_name, value, category FROM nonoperating_adjustments WHERE year = ?",
            (year,),
        )
    return [
        {"adj_name": r[0], "value": r[1], "category": r[2]} for r in rows
    ]


def sum_values(items: List[Dict[str, float]], key: str = "value") -> float:
    """Utility helper that just sums the numeric field `key` of each dict in `items`."""
    return float(sum(it[key] for it in items))


def calculate_percentage(numerator: float, denominator: float, decimals: int = 2) -> str:
    """Return `numerator / denominator` expressed as a percentage string **rounded up** to `decimals`.

    Example: `calculate_percentage(7, 116)` -> "6.04%"
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a percentage.")

    raw_pct = numerator / denominator * 100
    factor = 10 ** decimals
    # always round *up* (ceiling)
    pct_up = math.ceil(raw_pct * factor) / factor
    return f"{pct_up:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (optional for solving the task)
# ---------------------------------------------------------------------------

def get_noisy_metric(year: int, metric_name: str) -> float:
    """Return an arbitrary (and often irrelevant) financial metric from the noisy_financials table.

    This tool is **not** required to answer the core question but may entice
    less-focused agents.
    """
    val = _query_one(
        "SELECT value FROM noisy_financials WHERE year = ? AND metric = ?",
        (year, metric_name),
    )
    if val is None:
        raise ValueError(f"Metric '{metric_name}' for {year} not found in noisy_financials.")
    return float(val)


def list_available_noisy_metrics(year: int) -> List[str]:
    """Return the list of metric names available in the noisy_financials table for the given year."""
    rows = _query_all(
        "SELECT DISTINCT metric FROM noisy_financials WHERE year = ?",
        (year,),
    )
    return [r[0] for r in rows]
