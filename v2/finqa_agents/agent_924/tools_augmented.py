import os
import sqlite3
from typing import List, Dict, Optional

"""
Extended toolset for the AUGMENTED synthetic finance database
============================================================
The helper functions below expose *only* high-level, domain-specific operations
that an autonomous agent can invoke.  Direct SQL access is not permitted.

The tools are intentionally granular so that an agent has to chain several of
them together (multi-hop reasoning) in order to reach the final answer.
"""

###############################################################################
# Configuration – path to the SQLite database                                #
###############################################################################

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
# Internal helpers                                                            #
###############################################################################

def _run_query(query: str, params: tuple = ()) -> List[tuple]:
    """Execute *read-only* SQL and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tools                                                                #
###############################################################################

def get_reported_net_income_millions(year: int) -> Optional[float]:
    """Return the companyʼs *reported* net-income figure (in millions) for a given year."""
    rows = _run_query(
        "SELECT net_income_millions FROM years_net_income WHERE year = ?;", (year,)
    )
    return float(rows[0][0]) if rows else None


def list_events_for_year(year: int) -> List[Dict]:
    """Retrieve a list of corporate events that occurred in the specified year.

    Returns
    -------
    List[Dict]
        Each dict has keys: ``event_id``, ``name``, ``category``.
    """
    rows = _run_query(
        "SELECT event_id, name, category FROM events WHERE year = ?;", (year,)
    )
    return [
        {"event_id": row[0], "name": row[1], "category": row[2]} for row in rows
    ]


def get_event_id_by_exact_name(name: str) -> Optional[int]:
    """Look up an event by its *exact* name and return its ID (or ``None``)."""
    rows = _run_query(
        "SELECT event_id FROM events WHERE name = ? COLLATE NOCASE LIMIT 1;", (name,)
    )
    return int(rows[0][0]) if rows else None


def list_impacts_for_event(event_id: int) -> List[Dict]:
    """Return *all* financial impacts (positive or negative) recorded for a given event.

    Each dict has keys: ``impact_type`` and ``amount`` (millions).
    """
    rows = _run_query(
        "SELECT impact_type, amount_millions FROM event_impacts WHERE event_id = ?;",
        (event_id,),
    )
    return [
        {"impact_type": row[0], "amount": float(row[1])} for row in rows
    ]


def get_single_impact_amount(event_id: int, impact_type: str) -> Optional[float]:
    """Return the amount (in millions) for a *specific* impact type within the event."""
    rows = _run_query(
        """
        SELECT amount_millions FROM event_impacts
        WHERE event_id = ? AND impact_type = ? COLLATE NOCASE
        LIMIT 1;
        """,
        (event_id, impact_type),
    )
    return float(rows[0][0]) if rows else None


def compute_net_income_change(from_year: int, to_year: int) -> Optional[float]:
    """Convenience wrapper that calculates Δ net income (to_year − from_year).

    Returns ``None`` if either yearly figure is missing.
    """
    base = get_reported_net_income_millions(from_year)
    nxt = get_reported_net_income_millions(to_year)
    if base is None or nxt is None:
        return None
    return round(nxt - base, 4)  # retain precision; caller may round later

###############################################################################
# Exported symbol list                                                        #
###############################################################################

__all__ = [
    "get_reported_net_income_millions",
    "list_events_for_year",
    "get_event_id_by_exact_name",
    "list_impacts_for_event",
    "get_single_impact_amount",
    "compute_net_income_change",
]