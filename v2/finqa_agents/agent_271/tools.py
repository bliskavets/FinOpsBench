import sqlite3
import os
from typing import List, Dict, Optional

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

######################################################################
# Helper (internal) – do NOT expose as a tool to the agent.
######################################################################

def _fetch_one(query: str, params: tuple) -> Optional[int]:
    """Internal helper that runs a parameterised query and returns the first column of the first row (or None)."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row is not None else None

######################################################################
# Public tools – these are the functions an agent will be able to call.
######################################################################

def list_companies_with_full_time_counts() -> List[str]:
    """Return a list of company names (lower-case) that have a recorded full-time head-count."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT company_name
        FROM employee_counts
        WHERE employment_type = 'full_time'
          AND company_name != 'total'
        """
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows

def get_company_full_time_headcount(company_name: str) -> Optional[int]:
    """Return the full-time head-count for a specific company. If the figure is absent, return None."""
    return _fetch_one(
        """
        SELECT headcount
        FROM employee_counts
        WHERE lower(company_name) = lower(?)
          AND employment_type = 'full_time'
        """,
        (company_name,),
    )

def get_overall_full_time_headcount() -> Optional[int]:
    """Return the company-wide (total) full-time head-count. If absent, return None."""
    return _fetch_one(
        """
        SELECT headcount
        FROM employee_counts
        WHERE company_name = 'total'
          AND employment_type = 'full_time'
        """,
        tuple(),
    )