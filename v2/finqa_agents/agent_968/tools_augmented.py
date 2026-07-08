"""
tools_augmented.py
------------------
A richer set of helper tools that sit on top of the *augmented* synthetic
SQLite database (synthetic_finance.db).  The goal is to give an LLM agent
a reasonably granular API surface that forces multi-step reasoning while still
providing all of the information required to answer questions about a
particular company’s cash position.

All numeric values are stored and returned *in millions of U.S. dollars*.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional

DB_PATH = "synthetic_finance.db"  # default path used in the environment

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_company_id(conn: sqlite3.Connection, company_name: str) -> Optional[int]:
    cur = conn.cursor()
    cur.execute("SELECT id FROM companies WHERE name = ?;", (company_name,))
    row = cur.fetchone()
    return None if row is None else row[0]


def _fetchall_dict(cur: sqlite3.Cursor) -> List[Dict[str, object]]:
    """Transform *cur.fetchall()* into a list-of-dicts for nicer ergonomics."""
    col_names = [c[0] for c in cur.description]
    rows = cur.fetchall()
    return [dict(zip(col_names, r)) for r in rows]

# ---------------------------------------------------------------------------
# Exposed tool functions
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return an alphabetically-sorted list of all company names in the DB."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def list_years_for_company(company_name: str) -> List[int]:
    """
    Given a *company_name*, return the fiscal years for which *any* cash
    component data exist, sorted ascending.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cid = _get_company_id(conn, company_name)
        if cid is None:
            raise ValueError(f"No such company: {company_name}")
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT year
            FROM   cash_components
            WHERE  company_id = ?
            ORDER  BY year;
            """,
            (cid,),
        )
        return [row[0] for row in cur.fetchall()]


def list_cash_component_names(company_name: str, year: int) -> List[str]:
    """
    Return all component names (e.g. "cash and cash equivalents ( 1 )",
    "credit facility 2014 undrawn", …) recorded for *company_name* in *year*.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cid = _get_company_id(conn, company_name)
        if cid is None:
            raise ValueError(f"No such company: {company_name}")
        cur = conn.cursor()
        cur.execute(
            """
            SELECT component
            FROM   cash_components
            WHERE  company_id = ? AND year = ?
            ORDER  BY component;
            """,
            (cid, year),
        )
        return [row[0] for row in cur.fetchall()]


def get_component_amount(company_name: str, year: int, component_name: str) -> int:
    """
    Return the *amount* (in millions) for the specified *component_name* of
    *company_name* in *year*.

    Raises
    ------
    ValueError if the component is not found.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cid = _get_company_id(conn, company_name)
        if cid is None:
            raise ValueError(f"No such company: {company_name}")
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM   cash_components
            WHERE  company_id = ? AND year = ? AND component = ?;
            """,
            (cid, year, component_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Component '{component_name}' not found for {company_name} in {year}."
            )
        return int(row[0])

# ---------------------------------------------------------------------------
# Supplementary / distractor tools (may not be needed for every task)
# ---------------------------------------------------------------------------

def get_credit_facility_amount(company_name: str, year: int) -> Optional[int]:
    """
    Convenience wrapper that returns the amount recorded under the component
    "credit facility 2014 undrawn" for the given company/year, or *None* if the
    component does not exist.  Mostly a distractor for this particular task.
    """
    try:
        return get_component_amount(company_name, year, "credit facility 2014 undrawn")
    except ValueError:
        return None


def get_negative_cash_components(company_name: str, year: int) -> Dict[str, int]:
    """
    Return a mapping of *component_name ➜ amount* for any components with a
    negative value (e.g. consolidated VRE adjustments).  This is usually not
    relevant to computing headline cash balances but is exposed as additional
    information an agent might explore.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cid = _get_company_id(conn, company_name)
        if cid is None:
            raise ValueError(f"No such company: {company_name}")
        cur = conn.cursor()
        cur.execute(
            """
            SELECT component, amount
            FROM   cash_components
            WHERE  company_id = ? AND year = ? AND amount < 0;
            """,
            (cid, year),
        )
        return {component: amt for component, amt in cur.fetchall()}
