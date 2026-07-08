"""Tools available for the guarantees scenario.
Each tool hides direct SQL access and provides a small, well–documented
API that an agent can chain together to obtain the final answer.
All monetary amounts are expressed in millions of U.S. dollars.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any

# The database file name that synthetic_db_generator.py creates.
_DB_PATH = Path("synthetic_finance.db")

############################################################
# Helper: internal DB query (NOT exposed to the agent)     #
############################################################

def _query(sql: str, params: tuple = ()) -> List[tuple]:
    """Run a read-only query against the synthetic DB and return rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

############################################################
# Public tools (these are the functions the agent can call) #
############################################################

def get_guarantee_categories(year: int) -> List[str]:
    """Return the list of guarantee categories that exist for the given year.

    Example: get_guarantee_categories(2016) ➜ ["lease_obligations", "credit_facilities"]
    """
    sql = """
        SELECT DISTINCT category
        FROM parent_company_guarantees
        WHERE year = ?
    """
    rows = _query(sql, (year,))
    return [r[0] for r in rows]


def get_guarantee_amount(year: int, category: str) -> float:
    """Return the monetary amount (in millions) guaranteed by the parent company
    for the specified year and category.

    If no record exists, returns 0.0.
    """
    sql = """
        SELECT amount_mm
        FROM parent_company_guarantees
        WHERE year = ? AND category = ?
        LIMIT 1
    """
    rows = _query(sql, (year, category))
    return float(rows[0][0]) if rows else 0.0


def list_available_years() -> List[int]:
    """Return the list of years for which the database contains guarantee data.
    This tool is mostly informational and may not be required to answer the
    target question, but an agent could use it to discover the relevant year.
    """
    sql = "SELECT DISTINCT year FROM parent_company_guarantees ORDER BY year;"
    rows = _query(sql)
    return [int(r[0]) for r in rows]


# A registry of all exported tools for dynamic loading in agent.py
TOOLS: Dict[str, Any] = {
    "get_guarantee_categories": get_guarantee_categories,
    "get_guarantee_amount": get_guarantee_amount,
    "list_available_years": list_available_years,
}
