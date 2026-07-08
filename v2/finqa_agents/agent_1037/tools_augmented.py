import sqlite3
from typing import List, Tuple, Dict

"""
Tools for accessing the augmented synthetic_finance.db database.
The DB schema (see synthetic_db_generator_augmented.py) contains the following
relevant tables:
  • companies(id, ticker, name)
  • eps_types(id, label, description)
  • eps_data(company_id, year, eps_type_id, value, unit)
  • revenues(company_id, year, revenue)          — distractor
  • debt_levels(company_id, date, debt_usd_m)    — distractor

The main path to answer the target question involves:
    1. translate a human-readable company identifier (e.g. name or ticker)
       into company_id              ->   get_company_id()
    2. translate an EPS label (e.g. "adjusted") into eps_type_id
                                        ->   get_eps_type_id()
    3. pull the EPS values for the two comparison years
                                        ->   fetch_eps_value()
    4. compute the percentage change      ->   calculate_percentage_change()

Extra helper / distractor tools are supplied to enlarge the toolset and make
search harder for an agent (e.g. get_company_revenue, list_all_companies).
"""

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (not exported)
# ---------------------------------------------------------------------------

def _fetch_single(query: str, params: Tuple) -> Tuple:
    """Execute a SELECT that must return exactly one row, one column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data found for given parameters: %s" % str(params))
    return row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Main exported utilities
# ---------------------------------------------------------------------------

def list_all_companies() -> List[Dict[str, str]]:
    """Return a list of dictionaries with keys id, ticker, and name."""
    rows = _fetch_all("SELECT id, ticker, name FROM companies ORDER BY id")
    return [{"id": r[0], "ticker": r[1], "name": r[2]} for r in rows]


def get_company_id(identifier: str) -> int:
    """Return the company_id given a ticker symbol *or* company name (case-insensitive)."""
    # Try ticker first
    query = """
        SELECT id FROM companies
        WHERE LOWER(ticker) = LOWER(?) OR LOWER(name) = LOWER(?)
    """
    return int(_fetch_single(query, (identifier, identifier)))


def get_eps_type_id(label: str) -> int:
    """Return the eps_type_id for a given textual label (e.g. 'adjusted')."""
    query = "SELECT id FROM eps_types WHERE LOWER(label) = LOWER(?)"
    return int(_fetch_single(query, (label,)))


def fetch_eps_value(company_id: int, year: int, eps_type_id: int) -> float:
    """Retrieve EPS numeric value given IDs."""
    query = (
        "SELECT value FROM eps_data "
        "WHERE company_id = ? AND year = ? AND eps_type_id = ?"
    )
    return float(_fetch_single(query, (company_id, year, eps_type_id)))


def calculate_percentage_change(previous: float, current: float) -> float:
    """Compute ((current - previous)/previous)*100 ."""
    if previous == 0:
        raise ZeroDivisionError("Previous value is zero, cannot compute percent change.")
    return (current - previous) / previous * 100.0

# ---------------------------------------------------------------------------
# Distractor helpers (not required for the answer but available)
# ---------------------------------------------------------------------------

def get_company_revenue(company_identifier: str, year: int) -> float:
    """Return revenue (in millions USD) for a company in a given year."""
    cid = get_company_id(company_identifier)
    query = "SELECT revenue FROM revenues WHERE company_id = ? AND year = ?"
    return float(_fetch_single(query, (cid, year)))


def list_eps_types() -> List[str]:
    """Return all available EPS type labels as a list of strings."""
    rows = _fetch_all("SELECT label FROM eps_types ORDER BY id")
    return [r[0] for r in rows]


__all__ = [
    "list_all_companies",
    "get_company_id",
    "get_eps_type_id",
    "fetch_eps_value",
    "calculate_percentage_change",
    # distractors
    "get_company_revenue",
    "list_eps_types",
]
