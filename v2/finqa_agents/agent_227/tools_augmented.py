import os
import sqlite3
from typing import List, Optional, Tuple

"""
-------------------------------------------------------------------------------
 tools_augmented.py
-------------------------------------------------------------------------------
This file defines the *only* public interface an autonomous agent will have to
interact with the augmented synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

Compared with the minimal tool-set from tools.py, we intentionally expose a
broader – yet still abstracted – surface so that the agent must chain multiple
calls to arrive at the correct answer.  Several extra / distracting helpers are
included as well.  No raw SQL access is provided.
-------------------------------------------------------------------------------
"""

DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a *read-only* SQLite connection to the finance DB."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _lookup_entity_id(name: str) -> Optional[int]:
    """Translate a human-friendly entity name to its numeric ID."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM entities WHERE lower(name)=lower(?) LIMIT 1;", (name,))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public data-retrieval tools
# ---------------------------------------------------------------------------

def list_all_entities() -> List[str]:
    """Return the names of all companies / indices present in the DB."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM entities ORDER BY name;")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def search_entities_by_keyword(keyword: str) -> List[str]:
    """Fuzzy search helper: return entity names that *contain* the keyword (case-insensitive)."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        like_expr = f"%{keyword.lower()}%"
        cur.execute("SELECT name FROM entities WHERE lower(name) LIKE ? ORDER BY name;", (like_expr,))
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_entity_type(name: str) -> Optional[str]:
    """Return the type of the entity – either 'company' or 'index'."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT type FROM entities WHERE lower(name)=lower(?) LIMIT 1;", (name,))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def list_available_cumulative_dates(entity_name: str) -> List[str]:
    """Return all ISO dates for which a cumulative basis value exists for the given entity."""
    ent_id = _lookup_entity_id(entity_name)
    if ent_id is None:
        return []
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT date FROM cumulative_values WHERE entity_id=? ORDER BY date;",
            (ent_id,),
        )
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_cumulative_basis_value(entity_name: str, date_iso: str) -> Optional[float]:
    """Return the $100-basis cumulative value for *entity_name* on *date_iso*."""
    ent_id = _lookup_entity_id(entity_name)
    if ent_id is None:
        return None
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT basis_val FROM cumulative_values
            WHERE entity_id=? AND date=? LIMIT 1;
            """,
            (ent_id, date_iso),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()


def get_first_and_last_cumulative_values(entity_name: str) -> Optional[Tuple[str, float, str, float]]:
    """Convenience shortcut – return (earliest_date, value, latest_date, value) for an entity."""
    ent_id = _lookup_entity_id(entity_name)
    if ent_id is None:
        return None
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT date, basis_val FROM cumulative_values WHERE entity_id=? ORDER BY date;",
            (ent_id,),
        )
        rows = cur.fetchall()
        if len(rows) == 0:
            return None
        first_date, first_val = rows[0]
        last_date, last_val = rows[-1]
        return first_date, first_val, last_date, last_val
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Finance-calculation helpers
# ---------------------------------------------------------------------------

def calculate_percentage_return(start_value: float, end_value: float) -> float:
    """Return percentage change between *start_value* and *end_value*, rounded to the nearest whole %."""
    if start_value == 0:
        raise ValueError("start_value cannot be zero when computing percentage return")
    return round((end_value - start_value) / start_value * 100)


def get_fiscal_year_end_date(year: int) -> str:
    """Helper that returns the fiscal-year-end date (September-30) for a given *year*."""
    return f"{year}-09-30"

# ---------------------------------------------------------------------------
# Distraction / auxiliary (not needed for the Apple-return task)
# ---------------------------------------------------------------------------

def get_latest_dividend(entity_name: str) -> Optional[Tuple[str, float]]:
    """Return the most recent (ex_date, amount) dividend record for *entity_name*, if any."""
    ent_id = _lookup_entity_id(entity_name)
    if ent_id is None:
        return None
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ex_date, amount FROM dividends
            WHERE entity_id=? ORDER BY ex_date DESC LIMIT 1;
            """,
            (ent_id,),
        )
        row = cur.fetchone()
        if row:
            return row[0], float(row[1])
        return None
    finally:
        conn.close()

__all__ = [
    # discovery helpers
    "list_all_entities",
    "search_entities_by_keyword",
    "get_entity_type",

    # cumulative value access
    "list_available_cumulative_dates",
    "get_cumulative_basis_value",
    "get_first_and_last_cumulative_values",

    # calculations / date helpers
    "calculate_percentage_return",
    "get_fiscal_year_end_date",

    # distractions
    "get_latest_dividend",
]