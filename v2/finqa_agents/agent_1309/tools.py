"""tools.py

Utility abstraction layer on top of the SQLite data-base created by
`synthetic_db_generator.py`.  These helper functions are the ONLY way an agent
can access the numbers that live inside the DB – direct SQL is forbidden.

Every tool follows a very small surface and tries to expose **just enough**
information so that answering the question requires several hops.

DB file name is hard-coded to the default produced by the generator
(`synthetic_finance.db`).  All numeric amounts are expressed in **billions of
USD** exactly as stored in the table.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any

_DB_PATH = Path("synthetic_finance.db").resolve()

###############################################################################
# Internal helpers (NOT exposed as tools)
###############################################################################

def _open_conn() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic DB was not found at {} – make sure you have executed "
            "synthetic_db_generator.py first.".format(_DB_PATH)
        )
    return sqlite3.connect(str(_DB_PATH))

###############################################################################
#  TOOL #1 --------------------------------------------------------------------
###############################################################################

def list_all_usage_events() -> List[Dict[str, Any]]:
    """Return *identifiers* and *descriptions* of every usage event.

    Example return (order not guaranteed):
        [
            {"id": 1, "description": "Net IPO proceeds"},
            {"id": 3, "description": "Funding of escrow account"},
            ...
        ]
    """
    conn = _open_conn()
    try:
        cur = conn.execute(
            "SELECT id, description FROM ipo_proceeds_usage ORDER BY id"
        )
        rows = cur.fetchall()
        return [{"id": r[0], "description": r[1]} for r in rows]
    finally:
        conn.close()

###############################################################################
#  TOOL #2 --------------------------------------------------------------------
###############################################################################

def get_usage_amount_billions_by_id(event_id: int) -> float:
    """Given an *event id* (see list_all_usage_events), return its amount.

    Positive numbers mean money coming **in** (inflow).  Negative numbers mean
    money going **out** (outflow).  All units are *billions of USD*.
    """
    conn = _open_conn()
    try:
        cur = conn.execute(
            "SELECT amount_billions FROM ipo_proceeds_usage WHERE id = ?", (event_id,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No usage event with id {event_id} found.")
        return float(row[0])
    finally:
        conn.close()

###############################################################################
#  TOOL #3 --------------------------------------------------------------------
###############################################################################

def get_net_ipo_proceeds_amount() -> float:
    """Return the total *net* proceeds from the IPO (billions USD)."""
    conn = _open_conn()
    try:
        cur = conn.execute(
            "SELECT amount_billions FROM ipo_proceeds_usage WHERE description = ?",
            ("Net IPO proceeds",),
        )
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("Net IPO proceeds row missing in DB – data corruption?")
        return float(row[0])
    finally:
        conn.close()

###############################################################################
#  TOOL #4 --------------------------------------------------------------------
###############################################################################

def compute_percentage(part: float, total: float, absolute_value: bool = True) -> str:
    """Return `part / total * 100` formatted with one decimal place and a % sign.

    By default, *part* is converted to its absolute value because the DB stores
    outflows as negative numbers.  Set `absolute_value=False` if you really
    want to keep the sign.
    """
    if absolute_value:
        part = abs(part)
    if total == 0:
        raise ZeroDivisionError("Cannot compute percentage – denominator is zero.")
    percentage = round(part / total * 100, 1)
    return f"{percentage}%"