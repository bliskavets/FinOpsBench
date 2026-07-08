"""
Augmented set of tools that operate on the *augmented* synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

The database schema (see generator for details):
------------------------------------------------
BusinessUnit(id INTEGER PK, name TEXT UNIQUE, parent_id INTEGER FK)
RevenueFact (business_unit_id INTEGER FK -> BusinessUnit.id,
             fiscal_year INTEGER,
             fiscal_quarter INTEGER,   -- 1..4
             revenue_millions REAL)
PRIMARY KEY (business_unit_id, fiscal_year, fiscal_quarter)

The tools below intentionally expose **partial** functionality so that answering
questions typically requires multiple calls / hops.
"""

import sqlite3
from typing import List, Dict, Tuple

_DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exposed as tools)
###############################################################################

def _conn(db_path: str = _DB_PATH) -> sqlite3.Connection:
    """Return a read-only connection to the SQLite DB (foreign keys ON)."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

###############################################################################
# Tools exposed to the agent
###############################################################################

def list_all_business_units(db_path: str = _DB_PATH) -> List[str]:
    """Return the *names* of every business unit in the database (sorted)."""
    with _conn(db_path) as c:
        cur = c.cursor()
        cur.execute("SELECT name FROM BusinessUnit ORDER BY name ASC;")
        return [r[0] for r in cur.fetchall()]


def get_business_unit_id(business_unit_name: str, db_path: str = _DB_PATH) -> int:
    """Return the primary-key *id* for the given business-unit name.

    Raises
    ------
    ValueError if the name cannot be found (case-insensitive match).
    """
    with _conn(db_path) as c:
        cur = c.cursor()
        cur.execute(
            "SELECT id FROM BusinessUnit WHERE LOWER(name) = LOWER(?) LIMIT 1;",
            (business_unit_name,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Business unit '{business_unit_name}' not found in DB")
    return int(row[0])


def list_fiscal_years_for_unit(business_unit_id: int, db_path: str = _DB_PATH) -> List[int]:
    """Return a sorted list of fiscal years for which the given business unit has data."""
    with _conn(db_path) as c:
        cur = c.cursor()
        cur.execute(
            "SELECT DISTINCT fiscal_year FROM RevenueFact WHERE business_unit_id = ? ORDER BY fiscal_year ASC;",
            (business_unit_id,),
        )
        return [int(r[0]) for r in cur.fetchall()]


def get_quarterly_revenues(business_unit_id: int, fiscal_year: int, db_path: str = _DB_PATH) -> Dict[int, float]:
    """Return a mapping {quarter:int -> revenue_millions:float} for *one* business unit & year."""
    with _conn(db_path) as c:
        cur = c.cursor()
        cur.execute(
            """
            SELECT fiscal_quarter, revenue_millions
            FROM RevenueFact
            WHERE business_unit_id = ? AND fiscal_year = ?
            ORDER BY fiscal_quarter ASC;
            """,
            (business_unit_id, fiscal_year),
        )
        rows = cur.fetchall()
    return {int(q): float(val) for q, val in rows}


def compute_annual_revenue(business_unit_id: int, fiscal_year: int, db_path: str = _DB_PATH) -> float:
    """Return the *sum* of four quarters' revenue for the given BU & year.

    Note: Does **not** round – caller can round/format as needed.
    """
    quarters = get_quarterly_revenues(business_unit_id, fiscal_year, db_path)
    if not quarters:
        raise ValueError(
            f"No revenue data for business_unit_id={business_unit_id} in year={fiscal_year}."
        )
    return sum(quarters.values())


def get_quarterly_revenue_for_all_units(fiscal_year: int, fiscal_quarter: int, db_path: str = _DB_PATH) -> List[Tuple[str, float]]:
    """Return [(business_unit_name, revenue)] for all units for the specified quarter.
    This tool is *not* needed for the main task; it exists as a potential distractor.
    """
    with _conn(db_path) as c:
        cur = c.cursor()
        cur.execute(
            """
            SELECT B.name, R.revenue_millions
            FROM RevenueFact R
            JOIN BusinessUnit B ON B.id = R.business_unit_id
            WHERE R.fiscal_year = ? AND R.fiscal_quarter = ?
            ORDER BY B.name ASC;
            """,
            (fiscal_year, fiscal_quarter),
        )
        return [(name, float(rev)) for name, rev in cur.fetchall()]
