import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

"""
Augmented Tool Set for Synthetic Finance Environment
----------------------------------------------------
These tools sit on top of the *augmented* SQLite schema produced by
`synthetic_db_generator_augmented.py`.  They purposefully expose only
small, well-scoped pieces of information so that an agent must stitch
several calls together to answer the final question.

Key design goals:
1. Multi-hop retrieval – no single call gives the whole answer.
2. Noise – extra tools / decoy data that are not required for the real
   task are included to increase search space.
3. Human-readable doc-strings – the agent can reason about what each tool
   does, but still needs to discover the correct sequence.
"""

###############################################################################
# Internal helpers                                                            #
###############################################################################

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _ensure_db_exists():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "synthetic_finance.db not found. Make sure the DB generator was run first."
        )


def _fetch_one(query: str, params: Tuple[Union[int, str], ...]):
    _ensure_db_exists()
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Requested data not found in the synthetic database.")
    return row[0]


def _fetch_all(query: str, params: Tuple[Union[int, str], ...]) -> List[tuple]:
    _ensure_db_exists()
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public agent-facing tools                                                   #
###############################################################################

# ---------- Lease-type exploration tools ----------

def get_lease_type_id(lease_type_name: str) -> int:
    """Return the internal numeric ID for a given lease type name (e.g., 'operating', 'capital')."""
    q = "SELECT lease_type_id FROM lease_types WHERE name = ?;"
    return _fetch_one(q, (lease_type_name.lower(),))


def list_available_lease_types() -> List[str]:
    """Return a list of all lease type names present in the database."""
    rows = _fetch_all("SELECT name FROM lease_types ORDER BY name;", tuple())
    return [r[0] for r in rows]

# ---------- Annual lease expense tools ----------

def get_expense_for_lease_type(lease_type_id: int, year: int) -> float:
    """Return the total lease expense (USD millions) for a given lease_type_id and fiscal year."""
    q = """
        SELECT amount FROM lease_expenses
        WHERE lease_type_id = ? AND fiscal_year = ?;
    """
    return _fetch_one(q, (lease_type_id, year))

# ---------- Facility discovery tools ----------

def list_facilities_by_lease_type(lease_type_id: int) -> List[str]:
    """Return a list of facility names that are associated with the supplied lease_type_id."""
    rows = _fetch_all(
        "SELECT name FROM facilities WHERE lease_type_id = ? ORDER BY name;", (lease_type_id,)
    )
    return [r[0] for r in rows]


def get_facility_id_by_name(facility_name: str) -> int:
    """Retrieve the internal facility_id for a facility given its exact name (case-insensitive)."""
    q = "SELECT facility_id FROM facilities WHERE lower(name) = lower(?);"
    return _fetch_one(q, (facility_name,))

# ---------- Facility valuation tools ----------

def get_facility_gross_cost(facility_id: int, year: int) -> float:
    """Return the gross cost (USD millions) recorded for a specific facility in a given year."""
    q = """
        SELECT gross_cost FROM facility_valuations
        WHERE facility_id = ? AND fiscal_year = ?;
    """
    return _fetch_one(q, (facility_id, year))


def get_facility_gross_cost_by_name(facility_name: str, year: int) -> float:
    """Shortcut helper: directly get gross cost for a facility identified by name and year."""
    fid = get_facility_id_by_name(facility_name)
    return get_facility_gross_cost(fid, year)

# ---------- Generic numerical helper ----------

def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Compute (numerator / denominator) * 100 rounded to the chosen decimal places."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    return round((numerator / denominator) * 100, decimals)

# ---------- Distractor / decoy tools ----------

def get_department_overhead(dept_id: int, year: int) -> float:
    """Return overhead cost for a department in a given year (not useful for the target task)."""
    q = "SELECT overhead FROM department_expenses WHERE dept_id = ? AND fiscal_year = ?;"
    return _fetch_one(q, (dept_id, year))
