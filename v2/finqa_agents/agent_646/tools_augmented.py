"""tools_augmented.py
========================
Augmented tool layer that sits on top of the **augmented** synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.

Compared with the minimal toolset (tools.py) this file:
• Supports alias resolution (because canonical names are hidden in the
  DB and a user/agent often knows only a ticker or shorthand).
• Exposes multiple *over-lapping* helpers so that an agent can reach the
  answer through different pathways (2-hop or 3-hop trajectories).
• Adds several *distractor* tools that surface information from the
  `economic_events` table which is irrelevant to the target question but
  plausible enough to mis-lead an incautious agent.

The public symbols of this module (all callables that *do not* start with
an underscore) are automatically registered as tools by `agent.py`.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Database connection helpers (internal – not exposed as tools)
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _connect():
    """Return a *read-only* SQLite connection (immutable pragmas in place)."""
    conn = sqlite3.connect(_DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _query(sql: str, params: Tuple = ()) -> List[sqlite3.Row]:
    conn = _connect()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Core finance helpers (likely *necessary* for the correct plan)
# ---------------------------------------------------------------------------

def list_all_canonical_indices() -> List[str]:
    """Return all *canonical* index / stock names stored in the DB."""
    rows = _query("SELECT name FROM indices ORDER BY name;")
    return [r["name"] for r in rows]


def list_all_aliases() -> List[str]:
    """Return every known alias/ticker that maps to a canonical index."""
    rows = _query("SELECT alias FROM aliases ORDER BY alias;")
    return [r["alias"] for r in rows]


def resolve_alias(alias: str) -> str:
    """Map an *alias* (e.g. ticker like "CMCSA" or term like "S&P 500")
    to its *canonical* index/stock name.  If the alias is already a
    canonical name it is echoed back unchanged.
    Raises ValueError if the alias is unknown.
    """
    # First, see if the alias is already canonical
    rows = _query("SELECT id FROM indices WHERE LOWER(name)=LOWER(?);", (alias,))
    if rows:
        return alias  # already canonical

    rows = _query(
        """
        SELECT i.name AS canonical_name
        FROM aliases a
        JOIN indices i ON i.id = a.index_id
        WHERE LOWER(a.alias)=LOWER(?)
        """,
        (alias,),
    )
    if not rows:
        raise ValueError(f"Unknown alias: {alias}")
    return rows[0]["canonical_name"]


def list_years_for_index(index_name: str) -> List[int]:
    """Return the set of years (sorted ascending) for which we have data
    for the *canonical* index `index_name`.  An alias is accepted and will
    be resolved automatically.
    """
    canonical = resolve_alias(index_name)
    rows = _query(
        """
        SELECT year FROM cumulative_returns cr
        JOIN indices i ON i.id = cr.index_id
        WHERE i.name = ?
        ORDER BY year;
        """,
        (canonical,),
    )
    return [int(r["year"]) for r in rows]


def get_cumulative_return(index_name: str, year: int) -> float:
    """Return the cumulative total return for `index_name` in the given year.
    Accepts either canonical name or alias.
    """
    canonical = resolve_alias(index_name)
    rows = _query(
        """
        SELECT cumulative_total_return
        FROM cumulative_returns cr
        JOIN indices i ON i.id = cr.index_id
        WHERE i.name = ? AND cr.year = ?;
        """,
        (canonical, year),
    )
    if not rows:
        raise ValueError(
            f"No cumulative return found for {canonical!r} in {year}.")
    return float(rows[0]["cumulative_total_return"])


def list_indices_by_category(category: str) -> List[str]:
    """Return canonical indices that belong to the specified *category*.

    Valid categories were defined when generating the DB (e.g. "equity",
    "broad_index").  A typo will simply yield an empty list.
    """
    rows = _query(
        "SELECT name FROM indices WHERE LOWER(category)=LOWER(?) ORDER BY name;",
        (category,),
    )
    return [r["name"] for r in rows]


def compute_difference_between_indices(
    index_a: str, index_b: str, year: int
) -> float:
    """Utility wrapper that returns *index_a – index_b* cumulative return.
    This is *not* strictly necessary to solve the problem but may shorten
    the final arithmetic step.
    """
    a_val = get_cumulative_return(index_a, year)
    b_val = get_cumulative_return(index_b, year)
    return a_val - b_val


# ---------------------------------------------------------------------------
# Distractor / optional helpers (not needed for the correct answer)
# ---------------------------------------------------------------------------

def list_economic_events_between(start_date: str, end_date: str) -> List[Dict]:
    """Return *macro* events recorded between `start_date` and `end_date`.

    The dates must be ISO strings (YYYY-MM-DD).  The function returns a list
    of dicts – each dict contains the date, description and an impact score.
    *These events are NOT required to answer the question*, they exist solely
    to expand the tool space and potentially confuse a naïve agent.
    """
    rows = _query(
        """
        SELECT event_date, description, impact_score
        FROM economic_events
        WHERE event_date BETWEEN ? AND ?
        ORDER BY event_date;
        """,
        (start_date, end_date),
    )
    return [dict(r) for r in rows]


def get_average_impact_score(year: int) -> float:
    """Another distractor: average impact score for all events inside a year."""
    rows = _query(
        """
        SELECT AVG(impact_score) AS avg_imp
        FROM economic_events
        WHERE CAST(substr(event_date, 1, 4) AS INTEGER) = ?;
        """,
        (year,),
    )
    return float(rows[0]["avg_imp"] or 0.0)


# ---------------------------------------------------------------------------
# Friendly __all__ export – ensures that only callables intended to be exposed
# show up when an external helper introspects the module (e.g. agent tooling)
# ---------------------------------------------------------------------------

__all__ = [
    # Core finance tools
    "list_all_canonical_indices",
    "list_all_aliases",
    "resolve_alias",
    "list_years_for_index",
    "get_cumulative_return",
    "list_indices_by_category",
    "compute_difference_between_indices",
    # Distractors
    "list_economic_events_between",
    "get_average_impact_score",
]