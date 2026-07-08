"""Augmented toolset wrapping the synthetic_finance.db (augmented version).

All public callables inside this file are available for a language-model agent.  
Every tool performs a narrowly-scoped SQL query – there is **no** generic SQL
interface exposed.  The path to the SQLite file is hard-coded so that the
environment stays self-contained.
"""
from __future__ import annotations

import sqlite3
from typing import List, Dict, Any

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple = ()) -> Any:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools (exported)
# ---------------------------------------------------------------------------

def find_issuer_id_by_name(partial_name: str) -> int:
    """Return the *exact* issuer id whose name matches the provided value (case-insensitive).

    If multiple issuers match the string, the first one by alphabetical order is
    returned.  Raises ``ValueError`` when nothing matches.
    """
    rows = _fetch_all(
        "SELECT id, name FROM issuers WHERE LOWER(name) LIKE LOWER(?) ORDER BY name",
        (f"%{partial_name}%",),
    )
    if not rows:
        raise ValueError(f"No issuer found matching: {partial_name}")
    return rows[0][0]


def list_security_ids_for_issuer(issuer_id: int) -> List[int]:
    """Return *all* security ids issued by a specific issuer (any type, any year)."""
    rows = _fetch_all(
        "SELECT id FROM securities WHERE issuer_id = ? ORDER BY id", (issuer_id,)
    )
    return [r[0] for r in rows]


def get_security_issue_year(security_id: int) -> int:
    """Return the calendar year of the given security (as integer, e.g. 2014)."""
    row = _fetch_one("SELECT issue_date FROM securities WHERE id = ?", (security_id,))
    if row is None:
        raise ValueError(f"Security id not found: {security_id}")
    return int(row[0].split("-")[0])


def get_security_type(security_id: int) -> str:
    """Return the ``security_type`` string for the provided security id."""
    row = _fetch_one("SELECT security_type FROM securities WHERE id = ?", (security_id,))
    if row is None:
        raise ValueError(f"Security id not found: {security_id}")
    return row[0]


def get_security_value_thousand(security_id: int) -> int:
    """Return the numeric value (in thousands) of a security in its original currency."""
    row = _fetch_one(
        "SELECT value_thousand FROM security_values WHERE security_id = ?", (security_id,)
    )
    if row is None:
        raise ValueError(f"No value recorded for security id {security_id}")
    return int(row[0])

# ---------------------------------------------------------------------------
# Distractor utilities (not required by the correct plan, but realistic)
# ---------------------------------------------------------------------------

def list_securities_by_type(security_type: str) -> List[int]:
    """Return ids for *all* securities of a given type across every issuer."""
    rows = _fetch_all(
        "SELECT id FROM securities WHERE security_type = ? ORDER BY issue_date", (security_type,)
    )
    return [r[0] for r in rows]


def calculate_average_security_value_for_year(year: int) -> float:
    """Return the average *face value* (in thousands) of *all* securities issued in a year.

    This helper aggregates data across every issuer / type and is provided only
    as a potential distraction.
    """
    rows = _fetch_all(
        """
        SELECT sv.value_thousand
        FROM securities s
        JOIN security_values sv ON sv.security_id = s.id
        WHERE strftime('%Y', s.issue_date) = ?
        """,
        (str(year),),
    )
    if not rows:
        raise ValueError(f"No securities issued in year {year}")
    values = [int(r[0]) for r in rows]
    return sum(values) / len(values)


def is_security_usd_denomination(security_id: int) -> bool:
    """Return *True* when the security is denominated in USD (always true in our DB).

    This function exists purely for additional branching possibilities during
    tool-use reasoning.
    """
    row = _fetch_one(
        "SELECT currency FROM security_values WHERE security_id = ?", (security_id,)
    )
    if row is None:
        raise ValueError(f"Security id not found: {security_id}")
    return row[0].upper() == "USD"