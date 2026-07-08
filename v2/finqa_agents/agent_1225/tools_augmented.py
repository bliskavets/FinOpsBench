"""tools_augmented.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
High-level, human-friendly toolbox that provides **abstractions** on top of the
augmented synthetic finance database created by ``synthetic_db_generator_augmented``.
Agents are expected to chain several of these tools to retrieve the information
needed to answer questions about five-year cumulative total returns and other
financial metrics.

The module purposefully exposes relatively low-granularity helpers so that the
correct reasoning path spans multiple steps (e.g. mapping a company name to an
internal identifier, inspecting the years for which a metric exists, fetching
the concrete value, computing relatives, etc.).  A handful of plausible but
ultimately irrelevant utilities is also included to increase the search space.
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional, Any

# ---------------------------------------------------------------------------
# Configuration – location of the augmented SQLite DB
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exposed as tools – kept private on purpose)
###############################################################################

def _fetchall(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    """Run a read-only query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple[Any, ...] = ()) -> Tuple:
    """Run a read-only query that should return **exactly one** row."""
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError(f"No data returned for params={params!r}")
    return rows[0]

###############################################################################
# Public tools — EXPOSED to the agent
###############################################################################

def get_entity_id(entity_name: str) -> int:
    """Translate a human entity name to the internal *entity_id* used in the DB.

    Example:
        get_entity_id("CME Group Inc.") -> 1  (the numeric identifier will vary)
    """
    row = _fetchone(
        "SELECT id FROM entities WHERE LOWER(name) = LOWER(?)", (entity_name.strip(),)
    )
    return row[0]


def list_available_metrics(entity_id: int) -> List[str]:
    """Return all metric codes stored for the given *entity_id*."""
    rows = _fetchall(
        "SELECT DISTINCT metric_code FROM performance WHERE entity_id = ? ORDER BY metric_code",
        (entity_id,),
    )
    return [r[0] for r in rows]


def list_years_for_entity_metric(entity_id: int, metric_code: str) -> List[int]:
    """Return every year in which *entity_id* has a record for *metric_code*."""
    rows = _fetchall(
        "SELECT year FROM performance WHERE entity_id = ? AND metric_code = ? ORDER BY year",
        (entity_id, metric_code),
    )
    return [r[0] for r in rows]


def get_metric_value(entity_id: int, year: int, metric_code: str) -> float:
    """Fetch the numeric *value* for the specified (entity_id, year, metric_code)."""
    row = _fetchone(
        """
        SELECT value
        FROM performance
        WHERE entity_id = ? AND year = ? AND metric_code = ?
        """,
        (entity_id, year, metric_code),
    )
    return float(row[0])


# ---------------------------------------------------------------------------
# Convenience utilities for common financial calculations
# ---------------------------------------------------------------------------

def compute_ratio(numerator: float, denominator: float) -> float:
    """Return *numerator / denominator* (no rounding)."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero in ratio computation.")
    return numerator / denominator


def round_to_two_decimals(value: float) -> float:
    """Round *value* to two decimal places following typical financial practice."""
    return round(value, 2)

# ---------------------------------------------------------------------------
# Additional/confuser tools – potentially useful but **not** required
# ---------------------------------------------------------------------------

def get_dividend_yield(entity_id: int, year: int) -> Optional[float]:
    """Return the dividend yield (%) for a company in a given year if present.

    Many entities do *not* have this metric stored; the function returns None in
    such cases.  Purely a distractor for the current benchmark.
    """
    rows = _fetchall(
        """
        SELECT value
        FROM performance
        WHERE entity_id = ? AND year = ? AND metric_code = 'DIV_YIELD'
        """,
        (entity_id, year),
    )
    return float(rows[0][0]) if rows else None


def get_random_peer_group_members(peer_group_name: str) -> List[str]:
    """Return the list of entity names that belong to *peer_group_name*.

    Exists mostly to enlarge the action space and misdirect simplistic agents.
    """
    rows = _fetchall(
        """
        SELECT e.name
        FROM peer_group_members pg
        JOIN entities e ON e.id = pg.entity_id
        WHERE LOWER(pg.peer_group) = LOWER(?)
        ORDER BY e.name
        """,
        (peer_group_name.strip(),),
    )
    return [r[0] for r in rows]
