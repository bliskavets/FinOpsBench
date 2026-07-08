import sqlite3
from typing import List, Optional, Union

"""
Tools (augmented version)
------------------------
These abstractions sit on top of the *augmented* synthetic_finance.db that was
created by `synthetic_db_generator_augmented.py`.  Compared with the base
version, the schema is now split across three tables (companies,
parameter_types, option_assumption_values).  The tools are intentionally low-
level so that an agent has to compose several of them to reach the final
answer, rather than calling a single helper that gives the value outright.

High-level view of the available helpers
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
1. Discovery helpers
   • list_companies()          -> ["Mastercard", "Visa", ...]
   • list_parameters()         -> ["risk_free_rate", "expected_volatility", ...]

2. ID-resolution helpers (because the fact table is keyed by integer IDs)
   • get_company_id(name)      -> int | None
   • get_param_id(name)        -> int | None

3. Data-fetch helpers (work with the numeric IDs)
   • get_available_years(company_id, param_id) -> [2007, 2008, 2009, ...]
   • fetch_param_value(company_id, param_id, year) -> float | None

4. Numerical helper (same as base env but re-exported here)
   • calculate_percentage_change(old_value, new_value)

5. Decoy helper – may mislead an unwary agent
   • fetch_estimated_risk_free_rate(company_id, year)  (uses the similarly
     named *risk_free_rate_estimate* parameter)
"""

DB_PATH = "synthetic_finance.db"  # Default location; overrideable via env / edit

# ---------------------------------------------------------------------------
# Internal connection helper
# ---------------------------------------------------------------------------

def _get_connection(path: str = DB_PATH):
    """Return a sqlite connection object (caller should use context-manager)"""
    return sqlite3.connect(path)

# ---------------------------------------------------------------------------
# Discovery helpers
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return all company names sorted alphabetically."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name ASC;")
        rows = cur.fetchall()
    return [r[0] for r in rows]

def list_parameters() -> List[str]:
    """Return all option-assumption parameter names sorted alphabetically."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM parameter_types ORDER BY name ASC;")
        rows = cur.fetchall()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# ID-resolution helpers (tiny wrappers so the agent has to chain calls)
# ---------------------------------------------------------------------------

def get_company_id(name: str) -> Optional[int]:
    """Resolve a company name to its surrogate key. Returns None if unknown."""
    with _get_connection() as conn:
        c = conn.cursor()
        c.execute("SELECT company_id FROM companies WHERE name = ?;", (name,))
        row = c.fetchone()
    return None if row is None else row[0]

def get_param_id(param_name: str) -> Optional[int]:
    """Resolve parameter name (e.g. 'risk_free_rate') to its ID. None if absent."""
    with _get_connection() as conn:
        c = conn.cursor()
        c.execute("SELECT param_id FROM parameter_types WHERE name = ?;", (param_name,))
        row = c.fetchone()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Data-level helpers
# ---------------------------------------------------------------------------

def get_available_years(company_id: int, param_id: int) -> List[int]:
    """Return sorted list of fiscal years that hold a value for the (company, param)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT fiscal_year
              FROM option_assumption_values
             WHERE company_id = ? AND param_id = ?
             ORDER BY fiscal_year ASC;
            """,
            (company_id, param_id),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]

def fetch_param_value(company_id: int, param_id: int, year: int) -> Optional[float]:
    """Return the numeric value for the given (company, param, year) triple."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
              FROM option_assumption_values
             WHERE company_id = ? AND param_id = ? AND fiscal_year = ?;
            """,
            (company_id, param_id, year),
        )
        row = cur.fetchone()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Numerical helper – unchanged from base env; re-exported for convenience
# ---------------------------------------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Return percentage change from old_value → new_value (rounded to one decimal)."""
    if old_value == 0:
        raise ValueError("Old value cannot be zero for percentage change calculation.")
    change = old_value - new_value  # positive when the metric declines
    return round((change / old_value) * 100, 1)

# ---------------------------------------------------------------------------
# Decoy helper (non-essential but potentially misleading)
# ---------------------------------------------------------------------------

def fetch_estimated_risk_free_rate(company_id: int, year: int) -> Optional[float]:
    """Return the *estimated* risk-free rate (decoy parameter)."""
    est_param_id = get_param_id("risk_free_rate_estimate")
    if est_param_id is None:
        return None
    return fetch_param_value(company_id, est_param_id, year)

# ---------------------------------------------------------------------------
# Public export list – what the agent can import from `tools_augmented`
# ---------------------------------------------------------------------------

__all__ = [
    "list_companies",
    "list_parameters",
    "get_company_id",
    "get_param_id",
    "get_available_years",
    "fetch_param_value",
    "calculate_percentage_change",
    "fetch_estimated_risk_free_rate",  # decoy
]