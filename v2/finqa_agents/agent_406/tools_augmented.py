"""
Augmented Tool Set for Synthetic Finance Environment
===================================================
All functions exposed in this module are **tools** that the agent can call.
They operate on the *augmented* SQLite database produced by
`synthetic_db_generator_augmented.py`.

The design goal is to make multi-hop reasoning necessary.  Therefore, we
provide small, single-responsibility helpers (e.g. list hedges → get valuation
→ aggregate → compute percentage change).  Additional, seemingly useful but
ultimately irrelevant helpers are added as potential distractors.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Any

_DB_PATH = Path("synthetic_finance.db")  # default location used by generator

###############################################################################
# Internal helpers – NOT exposed to the agent (no docstring)
###############################################################################

def _get_connection() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' not found. Generate it first "
            "using synthetic_db_generator_augmented.py."
        )
    conn = sqlite3.connect(str(_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

###############################################################################
# Exposed tools
###############################################################################

def list_hedge_ids_by_designation(designation: str, active_only: bool = True) -> List[int]:
    """Return a list of hedge IDs that match *designation* (e.g. "cash_flow").

    Args:
        designation: One of the designations present in the DB, for instance
            "cash_flow", "fair_value", "net_investment".
        active_only: When True (default) only hedges where *active = 1* are
            returned.  Setting it to False will also include inactive / closed
            hedges, which might be irrelevant noise.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        if active_only:
            cur.execute(
                "SELECT hedge_id FROM hedges WHERE designation = ? AND active = 1",
                (designation,),
            )
        else:
            cur.execute(
                "SELECT hedge_id FROM hedges WHERE designation = ?",
                (designation,),
            )
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()


def get_hedge_fair_value(hedge_id: int, year: int) -> float:
    """Return the *fair_value_million* for a given *hedge_id* and *year*.

    Raises ValueError if no valuation record exists for that combination.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fair_value_million
            FROM hedge_valuations
            WHERE hedge_id = ? AND year = ?
            """,
            (hedge_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No valuation found for hedge_id={hedge_id} in year={year}."
            )
        return float(row[0])
    finally:
        conn.close()


def aggregate_hedge_values(hedge_ids: List[int], year: int) -> float:
    """Return the sum of *fair_value_million* for the supplied *hedge_ids* in
    the specified *year*.
    """
    total = 0.0
    for hid in hedge_ids:
        total += get_hedge_fair_value(hid, year)
    return total


def list_years_with_valuations(hedge_ids: List[int]) -> List[int]:
    """Return a sorted list of distinct years for which ANY of the given
    *hedge_ids* has a valuation entry.  If multiple hedges contain the same
    year it will appear only once.
    """
    if not hedge_ids:
        return []
    conn = _get_connection()
    try:
        placeholders = ",".join("?" for _ in hedge_ids)
        query = (
            f"SELECT DISTINCT year FROM hedge_valuations "
            f"WHERE hedge_id IN ({placeholders}) ORDER BY year"
        )
        cur = conn.cursor()
        cur.execute(query, hedge_ids)
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()


def calculate_percentage_change(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    The result is rounded to *decimals* decimal places and formatted with a
    percent sign.  A negative sign indicates a decrease.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero for percentage change computation.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{round(pct, decimals)}%"

###############################################################################
# Extra distraction helpers (may entice the agent but are not required)
###############################################################################

def get_hedge_metadata(hedge_id: int) -> Dict[str, Any]:
    """Return a dictionary containing *designation*, *hedge_name*, *active*, and
    *inception_date* for the specified hedge.  Mostly informational.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT designation, hedge_name, active, inception_date FROM hedges WHERE hedge_id = ?",
            (hedge_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Hedge ID {hedge_id} does not exist.")
        return {
            "designation": row[0],
            "hedge_name": row[1],
            "active": bool(row[2]),
            "inception_date": row[3],
        }
    finally:
        conn.close()


def list_all_designations() -> List[str]:
    """Return a list of distinct hedge designations available in the DB.  Purely
    informational; not necessary for the target question.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT designation FROM hedges ORDER BY designation")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()