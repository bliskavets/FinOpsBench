import sqlite3
import os
from typing import List, Optional, Tuple, Dict

"""
Augmented tool-set for navigating the richer synthetic_finance.db produced by
synthetic_db_generator_augmented.py.  The goal is to expose *narrow* and
*composable* abstractions that require an agent to chain multiple calls to
arrive at the final answer – instead of giving everything in a single hop.

Schema recap (for implementers):
    companies(company_id PK, name TEXT UNIQUE, parent_company_id FK)
    employment_counts(company_id FK, year INT, employment_type TEXT, headcount INT)

NOTES FOR FUTURE MAINTAINERS:
    • Direct / raw SQL access is intentionally hidden from the agent.
    • All helpers prefixed with an underscore are internal and *not* tools.
"""

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")
###############################################################################
# INTERNAL HELPERS (NOT EXPOSED)
###############################################################################

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

###############################################################################
# PUBLIC TOOLS – AVAILABLE TO THE AGENT
###############################################################################

# ──────────────────────────────────────────────────────────────────────────────
# Company / hierarchy navigation
# ──────────────────────────────────────────────────────────────────────────────

def find_company_id_by_name(company_name: str) -> Optional[int]:
    """Return the *exact* company_id that matches the supplied company_name (case-insensitive)."""
    row = _fetchone(
        "SELECT company_id FROM companies WHERE lower(name) = lower(?)",
        (company_name,),
    )
    return row[0] if row else None


def list_subsidiary_company_ids(parent_company_id: int) -> List[int]:
    """Return a list of direct subsidiary company_ids for the given parent_company_id."""
    rows = _fetchall(
        "SELECT company_id FROM companies WHERE parent_company_id = ?",
        (parent_company_id,),
    )
    return [r[0] for r in rows]


def get_company_name(company_id: int) -> Optional[str]:
    """Return the name of the company for the given company_id."""
    row = _fetchone("SELECT name FROM companies WHERE company_id = ?", (company_id,))
    return row[0] if row else None

# ──────────────────────────────────────────────────────────────────────────────
# Employment figures
# ──────────────────────────────────────────────────────────────────────────────

def get_employment_headcount(company_id: int, year: int, employment_type: str) -> Optional[int]:
    """Return the headcount for a given company_id/year/employment_type triple.

    If no record exists or the headcount is NULL, returns None.
    """
    row = _fetchone(
        """
        SELECT headcount
        FROM employment_counts
        WHERE company_id = ? AND year = ? AND employment_type = ?
        """,
        (company_id, year, employment_type),
    )
    return row[0] if row and row[0] is not None else None


def list_years_with_headcount(company_id: int, employment_type: str) -> List[int]:
    """Return a list of years for which *some* (possibly NULL) row exists for the given company/employment_type."""
    rows = _fetchall(
        "SELECT year FROM employment_counts WHERE company_id = ? AND employment_type = ? ORDER BY year",
        (company_id, employment_type),
    )
    return [r[0] for r in rows]

# ──────────────────────────────────────────────────────────────────────────────
# Convenience utilities (still granular)
# ──────────────────────────────────────────────────────────────────────────────

def sum_full_time_headcount(company_ids: List[int], year: int) -> Optional[int]:
    """Return the sum of full-time headcounts for the specified companies in a given year.

    Skips companies where the headcount is NULL.  Returns None if *all* relevant
    rows are NULL or absent.
    """
    if not company_ids:
        return None
    placeholders = ",".join(["?"] * len(company_ids))
    query = f"""
        SELECT SUM(headcount)
        FROM employment_counts
        WHERE company_id IN ({placeholders})
          AND year = ?
          AND employment_type = 'full_time'
          AND headcount IS NOT NULL
    """
    row = _fetchone(query, tuple(company_ids) + (year,))
    return row[0] if row and row[0] is not None else None

# Expose names for star-import convenience
__all__ = [
    "find_company_id_by_name",
    "list_subsidiary_company_ids",
    "get_company_name",
    "get_employment_headcount",
    "list_years_with_headcount",
    "sum_full_time_headcount",
]