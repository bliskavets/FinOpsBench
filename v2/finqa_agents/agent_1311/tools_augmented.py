"""
tools_augmented.py
===================
Higher-level helper functions that expose abstracted access to the **augmented**
synthetic finance database created by ``synthetic_db_generator_augmented.py``.
The aim is to give a language-model agent just enough leverage to discover the
required facts while hiding raw SQL details and introducing some distracting
capabilities.

Key design goals
----------------
1.  Keep the original path toward the correct answer intact, but require the
    agent to perform at least **two hops** (two tool invocations) in order to
    arrive at the final result.
2.  Provide *additional* tools that return plausible but irrelevant data so
    that sub-optimal agents may follow the wrong trail.
3.  Ensure all returned objects are JSON-serialisable (plain Python types) so
    that smol-agents can pass them around easily.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Tuple

_DB_PATH_DEFAULT = "synthetic_finance.db"


def _open_connection(db_path: str = _DB_PATH_DEFAULT) -> sqlite3.Connection:
    """Open the SQLite database in *read-only* mode and return the connection."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"Database file '{db_path}' not found. Run the DB generator first."
        )

    # URI trick to force read-only – avoids accidental writes by the agent.
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row  # rows behave like dicts
    return conn


# ---------------------------------------------------------------------------
#  Metric-centric helpers (useful for the *correct* reasoning path)
# ---------------------------------------------------------------------------

def list_available_metrics(db_path: str = _DB_PATH_DEFAULT) -> List[str]:
    """Return a list of all metric names present in the DB (e.g. "depreciation")."""
    with _open_connection(db_path) as conn:
        cur = conn.execute("SELECT name FROM metrics ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_year_over_year_changes(metric_name: str, db_path: str = _DB_PATH_DEFAULT) -> List[Dict]:
    """Return *all* year-over-year change records for the given *metric_name*.

    Each element is a dict with:
        • year              – int, the current year (e.g. 2014)
        • compare_to_year   – int, the base year (e.g. 2013)
        • percent_change    – int, signed percentage (+7 → 7, −2 → -2)
    """
    query = (
        """
        SELECT y.year AS year, cy.year AS compare_to_year, yoy.percent_change
        FROM   year_over_year_changes AS yoy
        JOIN   metrics AS m   ON m.id   = yoy.metric_id
        JOIN   years   AS y   ON y.id   = yoy.year_id
        JOIN   years   AS cy  ON cy.id  = yoy.compare_to_year_id
        WHERE  m.name = ?
        ORDER BY y.year;
        """
    )
    with _open_connection(db_path) as conn:
        cur = conn.execute(query, (metric_name,))
        return [dict(row) for row in cur.fetchall()]


def get_percent_change(metric_name: str, year: int, compare_to_year: int,
                       db_path: str = _DB_PATH_DEFAULT) -> int:
    """Return the YoY percent change for *metric_name* in *year* vs *compare_to_year*.

    Raises ``ValueError`` if the requested record does not exist.
    """
    query = (
        """
        SELECT yoy.percent_change
        FROM   year_over_year_changes AS yoy
        JOIN   metrics AS m  ON m.id  = yoy.metric_id
        JOIN   years   AS y  ON y.id  = yoy.year_id
        JOIN   years   AS cy ON cy.id = yoy.compare_to_year_id
        WHERE  m.name = ? AND y.year = ? AND cy.year = ?;
        """
    )
    with _open_connection(db_path) as conn:
        cur = conn.execute(query, (metric_name, year, compare_to_year))
        row = cur.fetchone()

    if row is None:
        raise ValueError(
            f"No YoY record for metric='{metric_name}', year={year}, base={compare_to_year}."
        )
    return row[0]


# ---------------------------------------------------------------------------
#  Expense-related helpers (decoys – *not* needed for the target question)
# ---------------------------------------------------------------------------

def list_expense_categories() -> List[str]:
    """Return a static list of expense categories that exist in the DB."""
    # Leaving it static avoids hitting the DB while still looking plausible.
    return ["fuel", "taxes", "maintenance", "salaries", "rent"]


def get_expense_breakdown(year: int, db_path: str = _DB_PATH_DEFAULT) -> Dict[str, float]:
    """Return a mapping {category → amount_in_million_USD} for the given year.
    Provided purely as a distraction; **not** useful for the depreciation task.
    """
    query = (
        """
        SELECT category, amount_musd
        FROM   expense_breakdown AS e
        JOIN   years AS y ON y.id = e.year_id
        WHERE  y.year = ?;
        """
    )
    with _open_connection(db_path) as conn:
        cur = conn.execute(query, (year,))
        rows = cur.fetchall()
    return {row[0]: row[1] for row in rows}


# ---------------------------------------------------------------------------
#  Convenience helper (tempting one-hop shortcut – *also* a decoy)
# ---------------------------------------------------------------------------

def sum_percent_changes(metric_name: str, pairs: List[Tuple[int, int]],
                        db_path: str = _DB_PATH_DEFAULT) -> int:
    """Return the sum of percent changes for *metric_name* over multiple YoY pairs.

    Although this helper *could* be used to answer the target question in a
    single call, it deliberately **rejects** inputs where *len(pairs) < 2* to
    enforce a multi-hop solution in the reference plan.  Agents may still call
    it, but they need to collect at least two (year, compare_to_year) pairs
    first.
    """
    if len(pairs) < 2:
        raise ValueError("At least two (year, compare_to_year) pairs are required.")

    total = 0
    for year, compare_to_year in pairs:
        total += get_percent_change(metric_name, year, compare_to_year, db_path)
    return total
