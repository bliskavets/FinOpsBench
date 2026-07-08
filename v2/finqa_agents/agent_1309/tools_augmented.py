"""tools_augmented.py

Augmented abstraction layer on top of *synthetic_finance.db* produced by
`synthetic_db_generator_augmented.py`.

The schema is now split across three tables (company, ipo, ipo_proceeds_usage)
which means the agent needs to perform **several hops** before it can reach the
numbers required to answer the question.

All numeric amounts are expressed in *billions of USD* exactly as stored in the
DB.  The helper `compute_percentage()` is re-exported from here so that plans
remain compatible with the earlier, simpler tools file.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional

###############################################################################
# Constants & low-level helpers (NOT exposed as tools)                        #
###############################################################################
_DB_PATH = Path("synthetic_finance.db").resolve()


def _open_conn() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic DB not found at {_DB_PATH}. Did you run the generator?"
        )
    return sqlite3.connect(str(_DB_PATH))

###############################################################################
# Generic utility – kept public on purpose (mirrors the minimal tools file)   #
###############################################################################

def compute_percentage(part: float, total: float, absolute_value: bool = True) -> str:
    """Compute `part / total * 100` rounded to one decimal and suffixed with "%".

    By default the *part* is converted to its absolute value because outflows
    are recorded as negative numbers in the DB.  Pass `absolute_value=False`
    to preserve the sign.
    """
    if absolute_value:
        part = abs(part)
    if total == 0:
        raise ZeroDivisionError("Cannot compute percentage – denominator is zero.")
    return f"{round(part / total * 100, 1)}%"

###############################################################################
# TOOL 1 – Discover companies                                                #
###############################################################################

def list_all_companies() -> List[Dict[str, Any]]:  # noqa: D401
    """Return identifiers & names of every company present in the DB.

    Example output:
        [
            {"company_id": 1, "name": "Visa Inc."},
            {"company_id": 2, "name": "Acme Technologies"},
            ...
        ]
    """
    conn = _open_conn()
    try:
        cur = conn.execute("SELECT company_id, name FROM company ORDER BY company_id")
        rows = cur.fetchall()
        return [{"company_id": r[0], "name": r[1]} for r in rows]
    finally:
        conn.close()

###############################################################################
# TOOL 2 – Lookup company identifier by (partial) name                       #
###############################################################################

def find_company_id(name_substring: str) -> Optional[int]:  # noqa: D401
    """Return *company_id* whose name contains the given substring (case-insensitive).
    If multiple companies match, the **first** alphabetical match is returned.
    Returns `None` if no match.
    """
    needle = f"%{name_substring.lower()}%"
    conn = _open_conn()
    try:
        cur = conn.execute(
            """
            SELECT company_id, name
              FROM company
             WHERE LOWER(name) LIKE ?
             ORDER BY name ASC
            """,
            (needle,),
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])
    finally:
        conn.close()

###############################################################################
# TOOL 3 – List IPOs for a given company                                     #
###############################################################################

def list_ipos_for_company(company_id: int) -> List[Dict[str, Any]]:  # noqa: D401
    """Return all IPOs associated with *company_id*.

    Example output:
        [
            {"ipo_id": 1, "ipo_date": "2008-03-19", "net_proceeds_billions": 19.1},
            ...
        ]
    """
    conn = _open_conn()
    try:
        cur = conn.execute(
            """
            SELECT ipo_id, ipo_date, net_proceeds_billions
              FROM ipo
             WHERE company_id = ?
             ORDER BY ipo_date
            """,
            (company_id,),
        )
        rows = cur.fetchall()
        return [
            {"ipo_id": r[0], "ipo_date": r[1], "net_proceeds_billions": r[2]} for r in rows
        ]
    finally:
        conn.close()

###############################################################################
# TOOL 4 – Enumerate proceeds usage events for a specific IPO                #
###############################################################################

def list_usage_events_for_ipo(ipo_id: int) -> List[Dict[str, Any]]:  # noqa: D401
    """Return usage_id & description for every proceeds usage event linked to *ipo_id*.
    """
    conn = _open_conn()
    try:
        cur = conn.execute(
            """
            SELECT usage_id, description
              FROM ipo_proceeds_usage
             WHERE ipo_id = ?
             ORDER BY usage_id
            """,
            (ipo_id,),
        )
        rows = cur.fetchall()
        return [{"usage_id": r[0], "description": r[1]} for r in rows]
    finally:
        conn.close()

###############################################################################
# TOOL 5 – Fetch amount for a specific usage event                           #
###############################################################################

def get_usage_amount_billions(usage_id: int) -> float:  # noqa: D401
    """Return the *amount_billions* associated with *usage_id* (negative == outflow)."""
    conn = _open_conn()
    try:
        cur = conn.execute(
            "SELECT amount_billions FROM ipo_proceeds_usage WHERE usage_id = ?",
            (usage_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No usage_id {usage_id} in database.")
        return float(row[0])
    finally:
        conn.close()

###############################################################################
# TOOL 6 – Convenience: get net proceeds directly (requires IPO id)          #
###############################################################################

def get_net_proceeds_for_ipo(ipo_id: int) -> float:  # noqa: D401
    """Return `net_proceeds_billions` for the given *ipo_id*."""
    conn = _open_conn()
    try:
        cur = conn.execute(
            "SELECT net_proceeds_billions FROM ipo WHERE ipo_id = ?",
            (ipo_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No IPO with id {ipo_id} found.")
        return float(row[0])
    finally:
        conn.close()

###############################################################################
# TOOL 7 – Search usage events by keyword (within company scope)             #
###############################################################################

def search_usage_events(company_id: int, keyword: str) -> List[int]:  # noqa: D401
    """Return a list of *usage_id* whose description contains `keyword` (case-insensitive)
    and that belong to any IPO of the specified company.  Helpful but not
    strictly necessary – adds redundant path that could mislead the agent.
    """
    keyword_like = f"%{keyword.lower()}%"
    conn = _open_conn()
    try:
        cur = conn.execute(
            """
            SELECT u.usage_id
              FROM ipo_proceeds_usage AS u
              JOIN ipo               AS i ON i.ipo_id = u.ipo_id
             WHERE i.company_id = ?
               AND LOWER(u.description) LIKE ?
            """,
            (company_id, keyword_like),
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()