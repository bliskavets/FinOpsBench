#!/usr/bin/env python
"""
tools_augmented.py

Step 6 – Provide a *richer* set of tools that operate on the augmented
SQLite database created by *synthetic_db_generator_augmented.py*.

The tools purposely expose information in smaller chunks so that an agent
needs to perform several hops to obtain the final answer to the question:

    "what is the total value of restricted stock units outstanding at
     October 30 , 2010?"

They also include a handful of auxiliary / distractor utilities that are
*not* required for the correct solution, increasing the search space for
an LLM-based agent.

All tools hide raw SQL – agents can only interact through these
functions.  Returned objects are primitive Python types (int / float /
str / dict / list).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _run_query(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    """Execute a read-only query and return all rows as sqlite3.Row objects."""
    con = sqlite3.connect(_DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        cur = con.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Public tools (to be imported by the agent)
# ---------------------------------------------------------------------------

def get_rsu_position_ids_by_date(date_iso: str) -> List[int]:
    """
    Return a list of *position_id* values for RSU positions that are
    outstanding on the given date.

    A position represents a block of RSUs of a certain *rsu_type* that are
    outstanding *as of* `date_iso`.
    """
    rows = _run_query(
        """
        SELECT position_id
        FROM rsu_positions
        WHERE as_of_date = ?;
        """,
        (date_iso,),
    )
    return [int(r["position_id"]) for r in rows]


def get_units_for_position(position_id: int) -> Optional[int]:
    """Return the number of RSUs associated with *position_id*."""
    rows = _run_query(
        """
        SELECT units
        FROM rsu_positions
        WHERE position_id = ?
        LIMIT 1;
        """,
        (position_id,),
    )
    return int(rows[0]["units"]) if rows else None


def get_position_meta(position_id: int) -> Optional[Dict[str, str]]:
    """
    Obtain meta-data for a position – description, date and rsu_type.

    Returns a dict or *None* if the position does not exist.
    """
    rows = _run_query(
        """
        SELECT description, as_of_date, rsu_type
        FROM rsu_positions
        WHERE position_id = ?
        LIMIT 1;
        """,
        (position_id,),
    )
    if not rows:
        return None
    row = rows[0]
    return {
        "description": row["description"],
        "as_of_date": row["as_of_date"],
        "rsu_type": row["rsu_type"],
    }


def get_valuation_ids_for_position(position_id: int) -> List[int]:
    """List all valuation_id entries linked to *position_id*."""
    rows = _run_query(
        """
        SELECT valuation_id
        FROM rsu_position_valuation_map
        WHERE position_id = ?;
        """,
        (position_id,),
    )
    return [int(r["valuation_id"]) for r in rows]


def get_valuation_details(valuation_id: int) -> Optional[Dict[str, str]]:
    """
    Retrieve the valuation information for *valuation_id*.

    Returns a dict with keys:
        rsu_type, valuation_date, fair_value_per_share, currency
    """
    rows = _run_query(
        """
        SELECT rsu_type, valuation_date, fair_value_per_share, currency
        FROM rsu_valuations
        WHERE valuation_id = ?
        LIMIT 1;
        """,
        (valuation_id,),
    )
    if not rows:
        return None
    row = rows[0]
    return {
        "rsu_type": row["rsu_type"],
        "valuation_date": row["valuation_date"],
        "fair_value_per_share": float(row["fair_value_per_share"]),
        "currency": row["currency"],
    }


# ---------------------------------------------------------------------------
# Convenience utilities (helpful but *not essential*).  These can be used by
# an agent to cut down reasoning steps or may serve as red herrings.
# ---------------------------------------------------------------------------

def get_latest_usd_valuation_for_position(position_id: int) -> Optional[float]:
    """
    Return the *latest* USD fair-value-per-share for the given position.

    Iterates over linked valuations, filters to USD only, orders by
    valuation_date descending and returns the first entry’s value.
    """
    val_ids = get_valuation_ids_for_position(position_id)
    if not val_ids:
        return None

    # Gather all USD valuations with their dates
    usd_vals = []
    for vid in val_ids:
        det = get_valuation_details(vid)
        if det and det["currency"].upper() == "USD":
            usd_vals.append((det["valuation_date"], det["fair_value_per_share"]))

    if not usd_vals:
        return None

    # Sort by date (descending ISO-8601) and grab first
    latest_val = sorted(usd_vals, key=lambda x: x[0], reverse=True)[0]
    return latest_val[1]


# ---------------------------------------------------------------------------
# Distractor / exploratory tools (unused by the ground-truth plan)
# ---------------------------------------------------------------------------

def list_all_rsu_types() -> List[str]:
    """Return the set of distinct rsu_type values in the DB."""
    rows = _run_query("SELECT DISTINCT rsu_type FROM rsu_positions;")
    return [r["rsu_type"] for r in rows]


def get_average_fair_value_by_type(rsu_type: str) -> Optional[float]:
    """
    Provide the mean fair-value-per-share (USD only) for a given rsu_type.
    Returns *None* if no USD valuations exist for that type.
    """
    rows = _run_query(
        """
        SELECT AVG(fair_value_per_share) AS avg_val
        FROM rsu_valuations
        WHERE rsu_type = ? AND currency = 'USD';
        """,
        (rsu_type,),
    )
    val = rows[0]["avg_val"] if rows else None
    return float(val) if val is not None else None
