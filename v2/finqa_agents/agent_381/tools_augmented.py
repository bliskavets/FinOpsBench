"""Augmented toolset layered on top of the *augmented* synthetic finance
SQLite database produced by `synthetic_db_generator_augmented.py`.

The goal of this module is two-fold:
1. Provide just enough abstraction for an agent to retrieve the data that
   are *actually* needed to answer the question (average yearly
   amortisation rate for trademarks).
2. Add a few auxiliary / distracting helpers that expose additional,
   realistic-looking but ultimately irrelevant information so that the
   overall environment becomes less trivial to navigate.

Every public function in this file is considered a *tool* that an agent
may call via the ToolCallingAgent interface (smol-agents or similar).
The docstring of each function therefore aims to be self-contained and
human-readable.
"""
from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path
from typing import List, Tuple, Dict, Any

# Path to the database that the generator writes.
DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exposed)                                              #
###############################################################################

def _ro_conn() -> sqlite3.Connection:
    """Open a *read-only* connection to the SQLite database."""
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    try:
        return sqlite3.connect(uri, uri=True)
    except sqlite3.OperationalError:
        # Fallback if URI mode not supported by the platform.
        return sqlite3.connect(DB_PATH)


def _fetch_one(cur: sqlite3.Cursor, query: str, params: Tuple[Any, ...] = ()):
    cur.execute(query, params)
    return cur.fetchone()

###############################################################################
# Public tools                                                                #
###############################################################################

# ---------- Category discovery tools ---------------------------------------

def list_all_asset_categories() -> List[str]:
    """Return a list of *all* asset categories (tangible + intangible)."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT category_name FROM asset_categories ORDER BY category_name ASC;"
        )
        rows = [r[0] for r in cur.fetchall()]
    return rows


def list_intangible_asset_categories() -> List[str]:
    """Return names of *intangible* asset categories only."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT category_name
            FROM asset_categories
            WHERE asset_type = 'intangible'
            ORDER BY category_name ASC;
            """
        )
        rows = [r[0] for r in cur.fetchall()]
    return rows


def list_aliases_for_category(category_name: str) -> List[str]:
    """List alternative labels/aliases registered for a given category."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT alias_name
            FROM category_aliases ca
            JOIN asset_categories ac ON ac.category_id = ca.category_id
            WHERE lower(ac.category_name) = lower(?)
            ORDER BY alias_name ASC;
            """,
            (category_name,),
        )
        return [r[0] for r in cur.fetchall()]


def resolve_alias_to_category(alias_name: str) -> str:
    """Resolve an *alias* to its canonical category name.

    If the alias does not exist, raise ValueError.
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ac.category_name
            FROM category_aliases ca
            JOIN asset_categories ac ON ac.category_id = ca.category_id
            WHERE lower(ca.alias_name) = lower(?)
            LIMIT 1;
            """,
            (alias_name,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown alias: {alias_name}")
    return row[0]

# ---------- Metric retrieval ------------------------------------------------

def list_available_metrics(category_name: str) -> List[str]:
    """Return a list of metric names stored for the specific category."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT metric_name
            FROM category_metrics cm
            JOIN asset_categories ac ON ac.category_id = cm.category_id
            WHERE lower(ac.category_name) = lower(?)
            ORDER BY metric_name ASC;
            """,
            (category_name,),
        )
        return [r[0] for r in cur.fetchall()]


def get_category_metric(category_name: str, metric_name: str) -> Tuple[float, str]:
    """Retrieve the numeric *metric_value* and its *metric_unit*.

    Example: ``get_category_metric('trademarks', 'weighted_average_useful_life')`` → ``(7.0, 'years')``.
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT metric_value, metric_unit
            FROM category_metrics cm
            JOIN asset_categories ac ON ac.category_id = cm.category_id
            WHERE lower(ac.category_name) = lower(?)
              AND lower(cm.metric_name) = lower(?)
            LIMIT 1;
            """,
            (category_name, metric_name),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Metric '{metric_name}' not found for category '{category_name}'."
        )
    return float(row[0]), row[1]

# ---------- Simple computation tools ---------------------------------------

def inverse_as_percentage(value: float, *, decimals: int = 1) -> str:
    """Return ``1 / value`` expressed as a percentage string rounded to *decimals* places."""
    if value == 0:
        raise ValueError("Cannot compute inverse percentage for zero value.")
    pct = 100.0 / value
    return f"{round(pct, decimals)}%"

# ---------- Distractor / red-herring tools ----------------------------------

def get_quarterly_financials(line_item: str, start_date: date, end_date: date) -> List[Dict[str, Any]]:
    """Return quarterly amounts for *line_item* between *start_date* and *end_date* (inclusive).

    The data are **NOT** required for answering the current question, but mimic
    realistic tooling an analyst might have.
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT period_end, amount_usd
            FROM financial_statements
            WHERE lower(line_item) = lower(?)
              AND period_end BETWEEN ? AND ?
            ORDER BY period_end ASC;
            """,
            (line_item, start_date.isoformat(), end_date.isoformat()),
        )
        rows = cur.fetchall()
    return [
        {"period_end": period, "amount_usd": amount} for (period, amount) in rows
    ]


# Convenience list of all callables to register easily with smol-agents.
__all__ = [
    "list_all_asset_categories",
    "list_intangible_asset_categories",
    "list_aliases_for_category",
    "resolve_alias_to_category",
    "list_available_metrics",
    "get_category_metric",
    "inverse_as_percentage",
    "get_quarterly_financials",
]
