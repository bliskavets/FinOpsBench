"""
tools_augmented.py
------------------
High-level helper functions ("tools") for the *augmented* finance database.
Every function hides SQL completely – an agent is expected to call only these
Python helpers.  The toolbox is deliberately richer than strictly necessary so
that an agent must reason about which calls are relevant.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

_DB_PATH: str = "synthetic_finance.db"  # default location – the harness rebuilds it

# ---------------------------------------------------------------------------
# INTERNAL UTILITIES
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: Tuple | List = ()) -> List[Tuple]:
    """Execute *read-only* query and return all rows (disconnecting afterwards)."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params if isinstance(params, (list, tuple)) else (params,))
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# PUBLIC TOOLS  (visible to the agent)
# ---------------------------------------------------------------------------

# --- YEAR HELPERS -----------------------------------------------------------

def get_year_id(fiscal_year: int) -> Optional[int]:
    """Return the internal *year_id* for a given fiscal year (e.g. 2015)."""
    rows = _run_query(
        "SELECT year_id FROM years WHERE fiscal_year = ?;",
        (fiscal_year,),
    )
    return rows[0][0] if rows else None


def list_available_years() -> List[int]:
    """Return a list of all fiscal years present in the database (ascending)."""
    rows = _run_query("SELECT fiscal_year FROM years ORDER BY fiscal_year ASC;")
    return [r[0] for r in rows]

# --- CATEGORY LOOK-UP & FILTERS --------------------------------------------

def list_capex_category_codes(year: int) -> List[str]:
    """Return **codes** for CAPEX categories that have a numeric value for *year*."""
    yid = get_year_id(year)
    if yid is None:
        return []
    rows = _run_query(
        """
        SELECT c.code
        FROM capex_entries      AS e
        JOIN capex_categories   AS c ON c.category_id = e.category_id
        WHERE e.year_id = ? AND e.value IS NOT NULL;
        """,
        (yid,),
    )
    return [r[0] for r in rows]


def get_category_description(code: str) -> Optional[str]:
    """Translate a category *code* into its human-readable *description*."""
    rows = _run_query(
        "SELECT description FROM capex_categories WHERE code = ?;",
        (code,),
    )
    return rows[0][0] if rows else None


def filter_codes_by_keyword(codes: List[str], keyword: str) -> List[str]:
    """Return only those codes whose **description** contains *keyword*."""
    keyword_low = keyword.lower()
    matched: List[str] = []
    for code in codes:
        desc = get_category_description(code) or ""
        if keyword_low in desc.lower():
            matched.append(code)
    return matched

# --- CAPEX VALUES -----------------------------------------------------------

def get_capex_value(year: int, category_code: str) -> Optional[float]:
    """Return the numeric value for (*year*, *category_code*) or *None*."""
    yid = get_year_id(year)
    if yid is None:
        return None
    rows = _run_query(
        """
        SELECT e.value
        FROM capex_entries AS e
        JOIN capex_categories AS c ON c.category_id = e.category_id
        WHERE e.year_id = ? AND c.code = ?;
        """,
        (yid, category_code),
    )
    return rows[0][0] if rows else None

# --- GENERIC MATH -----------------------------------------------------------

def calculate_percentage(part: float, whole: float, decimals: int = 2) -> float:
    """Return *part* as a percentage of *whole* (rounded)."""
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing percentage.")
    return round(part / whole * 100, decimals)

# ---------------------------------------------------------------------------
# DISTRACTOR / GENERIC TOOLS -------------------------------------------------
# These helpers are *not* needed for the reference plan but may look tempting.
# ---------------------------------------------------------------------------

def list_kpi_metrics(year: int) -> List[str]:
    """Return names of KPI metrics stored for *year* (noise helper)."""
    yid = get_year_id(year)
    if yid is None:
        return []
    rows = _run_query(
        "SELECT metric_name FROM kpi_metrics WHERE year_id = ?;",
        (yid,),
    )
    return [r[0] for r in rows]


def get_kpi_value(year: int, metric_name: str) -> Optional[float]:
    """Return the KPI value (unrelated to the task) – another noise helper."""
    yid = get_year_id(year)
    if yid is None:
        return None
    rows = _run_query(
        "SELECT metric_value FROM kpi_metrics WHERE year_id = ? AND metric_name = ?;",
        (yid, metric_name),
    )
    return rows[0][0] if rows else None

# --- SMALL MATH UTILITIES (to encourage tooling instead of inline code) -----

def subtract(a: float, b: float) -> float:
    """Return *a − b* (simple arithmetic exposed as a tool)."""
    return a - b


def add(a: float, b: float) -> float:
    """Return *a + b* (simple arithmetic exposed as a tool – rarely needed)."""
    return a + b
