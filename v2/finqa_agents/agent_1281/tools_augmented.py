#!/usr/bin/env python3
"""
tools_augmented.py

A richer collection of *tools* that operate on the **augmented** synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

Design goals
------------
1. Expose only high-level, domain-flavoured utilities – never raw SQL – so that
   agents must chain several tool calls to reach the final answer.
2. Introduce extra (distractor) capabilities that appear useful but are NOT
   required for the current task, increasing the search space for the agent.
3. Preserve a clear, multi-hop route to the ground-truth answer:
       name/synonym  ->  metric_id  ->  yearly values  ->  delta

All monetary amounts are expressed in **millions**.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple, Dict, Any

###############################################################################
# INTERNAL HELPERS (NOT EXPOSED)
###############################################################################
_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _connect() -> sqlite3.Connection:
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{_DB_PATH}'. Did you run the generator?"
        )
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    # Enforce FK for safety although only reads are performed
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _fetch_one(query: str, params: Tuple[Any, ...]) -> sqlite3.Row | None:
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple[Any, ...] = ()) -> List[sqlite3.Row]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
# PUBLIC TOOLS (EXPORTED)
###############################################################################

def find_metric_id(metric_name_or_synonym: str) -> int:
    """Return the *metric_id* that corresponds to either a canonical metric name or
    any of its registered synonyms.

    Raises ValueError if the metric cannot be resolved.
    """
    # 1. Try canonical name first
    row = _fetch_one(
        "SELECT id FROM metrics WHERE LOWER(name) = LOWER(?)",
        (metric_name_or_synonym,),
    )
    if row:
        return int(row["id"])

    # 2. Fall back to synonyms
    row = _fetch_one(
        """
        SELECT metric_id
          FROM metric_synonyms
         WHERE LOWER(synonym) = LOWER(?)
        """,
        (metric_name_or_synonym,),
    )
    if row:
        return int(row["metric_id"])

    raise ValueError(f"Unable to resolve metric '{metric_name_or_synonym}'.")


def get_metric_value(metric_id: int, year: int) -> float:
    """Fetch the *amount_value* for the given metric and fiscal year (in millions)."""
    row = _fetch_one(
        """
        SELECT amount_value
          FROM metric_values
         WHERE metric_id = ? AND fiscal_year = ?
        """,
        (metric_id, year),
    )
    if not row:
        raise ValueError(
            f"No value found for metric_id={metric_id} in fiscal_year={year}."
        )
    return float(row["amount_value"])


def compute_delta(current: float, prior: float) -> float:
    """Return *current – prior* (in millions).  Positive → increase; negative → decrease."""
    return current - prior

###############################################################################
# DISTRACTOR / SUPPLEMENTARY TOOLS (not needed for the answer, but visible)
###############################################################################

def list_metric_synonyms(metric_name: str) -> List[str]:
    """Return all synonyms registered for the given *canonical* metric name."""
    metric_id = find_metric_id(metric_name)
    rows = _fetch_all(
        "SELECT synonym FROM metric_synonyms WHERE metric_id = ? ORDER BY synonym",
        (metric_id,),
    )
    return [r["synonym"] for r in rows]


def list_metrics_by_category(category: str) -> List[str]:
    """Return canonical metric names that belong to the specified *category* (case-insensitive)."""
    rows = _fetch_all(
        "SELECT name FROM metrics WHERE LOWER(category) = LOWER(?) ORDER BY name",
        (category,),
    )
    return [r["name"] for r in rows]


def year_over_year_growth(metric_name: str, start_year: int, end_year: int) -> float:
    """A convenience wrapper that computes the YoY change for *metric_name* between
    two years.  This is redundant for the primary task but could entice the
    agent down an alternative path.
    """
    metric_id = find_metric_id(metric_name)
    current = get_metric_value(metric_id, end_year)
    prior = get_metric_value(metric_id, start_year)
    return compute_delta(current, prior)


__all__ = [
    "find_metric_id",
    "get_metric_value",
    "compute_delta",
    # Supplementary exports below
    "list_metric_synonyms",
    "list_metrics_by_category",
    "year_over_year_growth",
]
