import sqlite3
from typing import Optional, List

"""
tools_augmented.py
------------------
This file defines the *augmented* tool layer that an agent can use to reason
about the Snap-on scenario.  The tools expose database information only via
well-defined, semantically meaningful helper functions.  The underlying SQLite
schema is created by ``synthetic_db_generator_augmented.py``.

Design goals
============
1.  The path to the ground-truth answer (the percent change in Snap-on’s
    cumulative return from fiscal-2015 to fiscal-2016) requires *multiple* tool
    invocations:
      a. Resolve the internal numeric ``company_id`` for the human-readable
         company name.
      b. Translate each *fiscal* year into the *calendar* year whose data row
         stores the cumulative return (special case for 2015).
      c. Fetch the cumulative return for the resolved ``company_id`` / calendar
         year pair.
      d. Perform the arithmetic percent-change calculation outside of the tool
         layer.
2.  Several additional tools are offered as plausible distractions (e.g.
    access to stock-index performance) so that agents have to decide which
    information is relevant.
3.  Direct, ad-hoc SQL is *not* permitted; every DB interaction must go
    through the helper defined below.
"""

_DB_PATH = "synthetic_finance.db"  # Path chosen by the DB generator.

# ---------------------------------------------------------------------------
# Low-level helper – *not* exposed as a tool
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple) -> Optional[float]:
    """Execute *sql* with *params* and return the first column of the first
    row, or ``None`` if no row matches.  The function intentionally does *no*
    error handling beyond that so that the public-facing tools can raise their
    own domain-specific exceptions.
    """
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            return None
        return row[0]


def _query_rows(sql: str, params: tuple = ()) -> List[tuple]:
    """Return *all* rows for the given query (convenience for list-returning
    tools)."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

# --- Core tools that are necessary for the ground-truth solution -----------

def get_company_id_by_name(company_name: str) -> int:
    """Return the internal ``company_id`` that corresponds to *company_name*.
    The lookup is case-insensitive.  Raises ``ValueError`` if the name is not
    found.
    """
    sql = "SELECT company_id FROM companies WHERE LOWER(name) = LOWER(?)"
    cid = _query_single_value(sql, (company_name,))
    if cid is None:
        raise ValueError(f"Unknown company name '{company_name}'.")
    return int(cid)


def get_calendar_year_for_fiscal(fiscal_year: int) -> int:
    """Translate a *fiscal* year into the *calendar* year that stores the
    cumulative-return data according to the mapping found in the
    ``fiscal_calendar_map`` table.
    """
    sql = "SELECT calendar_year FROM fiscal_calendar_map WHERE fiscal_year = ?"
    cal = _query_single_value(sql, (fiscal_year,))
    if cal is None:
        # Fallback assumption: identity mapping if no explicit row exists.
        return fiscal_year
    return int(cal)


def get_company_cumulative_return(company_id: int, calendar_year: int) -> float:
    """Return the cumulative total shareholder return for *company_id* in the
    specified *calendar_year*.  Raises ``ValueError`` if no data exist.
    """
    sql = """
        SELECT cumulative_return
        FROM performance
        WHERE company_id = ? AND calendar_year = ?
    """
    val = _query_single_value(sql, (company_id, calendar_year))
    if val is None:
        raise ValueError(
            f"No cumulative-return data for company_id={company_id}, year={calendar_year}."
        )
    return float(val)

# --- Supplementary / distractor tools -------------------------------------


def get_index_cumulative_return(index_name: str, calendar_year: int) -> float:
    """Return the cumulative TSR for the given equity *index_name* and
    *calendar_year*.  Included to add noise—this data is not required for the
    correct answer.
    """
    sql_idx = "SELECT index_id FROM indices WHERE LOWER(name) = LOWER(?)"
    idx_id = _query_single_value(sql_idx, (index_name,))
    if idx_id is None:
        raise ValueError(f"Unknown index '{index_name}'.")

    sql = """
        SELECT cumulative_return
        FROM index_performance
        WHERE index_id = ? AND calendar_year = ?
    """
    val = _query_single_value(sql, (idx_id, calendar_year))
    if val is None:
        raise ValueError(
            f"No index-performance data for '{index_name}' in year {calendar_year}."
        )
    return float(val)


def list_all_company_names() -> List[str]:
    """Return a list of all company names present in the database.  Purely
    informational—it does *not* help directly with the target calculation but
    may mislead an unwary agent to explore needless branches.
    """
    rows = _query_rows("SELECT name FROM companies ORDER BY name ASC")
    return [r[0] for r in rows]


def list_available_calendar_years() -> List[int]:
    """Return a sorted list of calendar years for which *some* data exist.
    Serves as additional, potentially distracting information.
    """
    rows = _query_rows("SELECT calendar_year FROM calendar_years ORDER BY calendar_year")
    return [int(r[0]) for r in rows]

# ---------------------------------------------------------------------------
# The public symbol list determines what gets imported via a wildcard.
# ---------------------------------------------------------------------------
__all__ = [
    # Core tools
    "get_company_id_by_name",
    "get_calendar_year_for_fiscal",
    "get_company_cumulative_return",
    # Supplementary tools
    "get_index_cumulative_return",
    "list_all_company_names",
    "list_available_calendar_years",
]