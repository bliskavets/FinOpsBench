import sqlite3
from typing import List, Dict, Tuple

"""tools_augmented.py
----------------------
Toolkit that sits on top of the *augmented* synthetic_finance.db produced by
synthetic_db_generator_augmented.py.  The DB schema is richer than in the
minimal environment.  These tools purposefully expose information in chunks so
that answering the main question requires multiple calls / reasoning hops.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers ( NOT exported )
# ---------------------------------------------------------------------------

def _get_connection():
    """Open the database in immutable read-only mode and return the connection."""
    return sqlite3.connect(f"file:{DB_PATH}?immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_companies(parent_only: bool = False) -> List[str]:
    """Return a list of *all* company names known to the DB.

    Parameters
    ----------
    parent_only : bool, optional
        If True, only top-level parents that **have subsidiaries** are
        returned.  Defaults to False.
    """
    query = (
        "SELECT DISTINCT parent_name FROM companies WHERE parent_name IS NOT NULL"
        if parent_only
        else "SELECT name FROM companies"
    )
    with _get_connection() as conn:
        cur = conn.execute(query)
        rows = cur.fetchall()
    return [r[0] for r in rows]


def list_subsidiaries(parent_name: str) -> List[str]:
    """Return subsidiaries that belong to the given *parent_name* (case-insensitive)."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT name FROM companies WHERE lower(parent_name) = lower(?) ORDER BY name ASC;",
            (parent_name,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_company_sector(company_name: str) -> str:
    """Return the sector recorded for *company_name* (e.g. \"utility\")."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT sector FROM companies WHERE lower(name)=lower(?);", (company_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Company '{company_name}' not found")
    return row[0]


def get_company_generation_breakdown(company_name: str) -> List[Tuple[str, int]]:
    """Return a list of (fuel_type, capacity_mw) tuples for *company_name*."""
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT fuel_type, capacity_mw
            FROM generating_units u
            JOIN companies c ON c.id = u.company_id
            WHERE lower(c.name) = lower(?)
            ORDER BY fuel_type
            """,
            (company_name,),
        )
        rows = cur.fetchall()
        if not rows:
            raise ValueError(f"Company '{company_name}' not found or has no generating units.")
    return [(fuel, cap) for fuel, cap in rows]


def get_company_total_capacity(company_name: str) -> int:
    """Return total dependable capacity (MW) for the given subsidiary."""
    breakdown = get_company_generation_breakdown(company_name)
    return sum(cap for _fuel, cap in breakdown)


def get_total_capacity_for_parent(parent_name: str) -> int:
    """Return aggregated capacity (MW) for **all subsidiaries** of *parent_name*."""
    subs = list_subsidiaries(parent_name)
    if not subs:
        raise ValueError(f"No subsidiaries recorded for parent '{parent_name}'.")
    total = 0
    for company in subs:
        total += get_company_total_capacity(company)
    return total


def list_companies_by_sector(sector: str) -> List[str]:
    """Return companies that belong to the provided *sector* (case-insensitive)."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT name FROM companies WHERE lower(sector)=lower(?) ORDER BY name ASC;",
            (sector,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


# Explicit export list so the agent loader knows what to expose
__all__ = [
    "list_companies",
    "list_subsidiaries",
    "get_company_sector",
    "get_company_generation_breakdown",
    "get_company_total_capacity",
    "get_total_capacity_for_parent",
    "list_companies_by_sector",
]