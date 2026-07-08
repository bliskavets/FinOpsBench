import sqlite3
from pathlib import Path
from typing import List, Optional

"""tools_augmented.py
A richer set of helper-tools that work with the **augmented** synthetic_finance.db
produced by synthetic_db_generator_augmented.py.

The database schema (see generator for details) contains:
  • companies(company_id, name)
  • award_types(award_type_id, name)
  • grants(grant_id, company_id, award_type_id, year, fair_value, cancelled)

These tools purposely expose only small, composable capabilities so that an
agent needs several hops to reach the final answer.  A few extra utilities are
included to add potential distraction.
"""

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level internal helpers (not intended to be called by the agent directly)
# ---------------------------------------------------------------------------

def _connect():
    """Return a context-managed sqlite3 connection to the synthetic DB."""
    return sqlite3.connect(DB_PATH)


def _query_single_value(query: str, params: tuple):
    """Helper that returns a single scalar result (or raises if none)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data returned for query with params {params}")
        return row[0]


def _query_list(query: str, params: tuple) -> List[tuple]:
    """Helper that runs a query and returns all rows as a list of tuples."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools (available to the agent)
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the names of all companies present in the database (alphabetical)."""
    rows = _query_list("SELECT name FROM companies ORDER BY name;", tuple())
    return [r[0] for r in rows]


def find_company_id(company_name: str) -> int:
    """Return the internal company_id for a given company name (case-insensitive).
    Raises if the company is not found.
    """
    return int(_query_single_value(
        "SELECT company_id FROM companies WHERE LOWER(name) = LOWER(?);",
        (company_name,),
    ))


def list_award_types() -> List[str]:
    """Return the names of all award/compensation types defined in the DB."""
    rows = _query_list("SELECT name FROM award_types ORDER BY name;", tuple())
    return [r[0] for r in rows]


def get_award_type_id(award_type_name: str) -> int:
    """Return the internal award_type_id for the specified award (case-insensitive)."""
    return int(_query_single_value(
        "SELECT award_type_id FROM award_types WHERE LOWER(name) = LOWER(?);",
        (award_type_name,),
    ))


def get_grant_fair_values(
    company_id: int,
    award_type_id: int,
    year: int,
    include_cancelled: bool = False,
) -> List[float]:
    """Return a list of fair-values for all grants that match the filters.

    Parameters
    ----------
    company_id : int
        ID of the company whose grants should be retrieved.
    award_type_id : int
        ID of the award type (e.g. RSU).
    year : int
        Calendar year of interest.
    include_cancelled : bool, default=False
        Whether to include grants that were subsequently cancelled/forfeited.
    """
    if include_cancelled:
        rows = _query_list(
            """
            SELECT fair_value FROM grants
            WHERE company_id = ? AND award_type_id = ? AND year = ?;""",
            (company_id, award_type_id, year),
        )
    else:
        rows = _query_list(
            """
            SELECT fair_value FROM grants
            WHERE company_id = ? AND award_type_id = ? AND year = ? AND cancelled = 0;""",
            (company_id, award_type_id, year),
        )
    return [float(r[0]) for r in rows]


def calculate_average(values: List[float]) -> Optional[float]:
    """Return the arithmetic mean of the provided list, or None if the list is empty."""
    if not values:
        return None
    return sum(values) / len(values)


def calculate_percent_change(old_value: float, new_value: float) -> float:
    """Compute the percent change from old_value (base) to new_value."""
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# Convenience wrappers (can act as shortcuts but still require >1 hop overall)
# ---------------------------------------------------------------------------

def get_average_fair_value_for_company_award_year(
    company_name: str, award_type_name: str, year: int
) -> float:
    """One-stop helper that internally chains several primitives.
    Provided for convenience; still requires the agent to supply correct
    arguments that must typically be discovered via other tools.
    """
    cid = find_company_id(company_name)
    aid = get_award_type_id(award_type_name)
    values = get_grant_fair_values(cid, aid, year)
    avg = calculate_average(values)
    if avg is None:
        raise ValueError("No matching grants found – cannot compute average.")
    return avg
