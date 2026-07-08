import sqlite3
from typing import List, Tuple, Union

"""
A richer – and deliberately more granular – toolset that sits on top of the
augmented synthetic_finance.db produced by *synthetic_db_generator_augmented.py*.

The functions purposefully require the agent to chain together several calls
(company name ➜ company-id ➜ type-id ➜ numeric amount ➜ arithmetic helper)
to reach the final answer.  A handful of higher-level / distractor helpers are
also included to amplify the search space.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper (NOT exposed as a tool) ------------------------------------
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Tuple = ()):  # internal use only
    """Execute a read-only query against the SQLite database and return rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Primitive LOOKUP tools -----------------------------------------------------
# ---------------------------------------------------------------------------

def get_company_id(company_name: str) -> int:
    """
    Return the primary-key id for a given company name.
    Example:  get_company_id("ETBH") -> 1 (deterministic by generator)
    """
    rows = _query_db("SELECT id FROM companies WHERE name = ?;", (company_name,))
    if not rows:
        raise ValueError(f"Company '{company_name}' not found in database")
    return int(rows[0][0])


def get_investment_type_id(type_name: str) -> int:
    """
    Return the primary-key id for a given investment type.
    Example: get_investment_type_id("FHLB stock") -> 1
    """
    rows = _query_db("SELECT id FROM investment_types WHERE type_name = ?;", (type_name,))
    if not rows:
        raise ValueError(f"Investment type '{type_name}' not found in database")
    return int(rows[0][0])


# ---------------------------------------------------------------------------
# Data retrieval tools -------------------------------------------------------
# ---------------------------------------------------------------------------

def get_investment_amount(company_id: int, type_id: int, year: int) -> float:
    """
    Fetch the recorded amount (in millions of USD) for one company / investment
    type / year triple.
    """
    rows = _query_db(
        """
        SELECT amount_million
        FROM   investments
        WHERE  company_id = ? AND type_id = ? AND year = ?;
        """,
        (company_id, type_id, year),
    )
    if not rows:
        raise ValueError("No matching investment record found")
    return float(rows[0][0])


# ---------------------------------------------------------------------------
# Generic arithmetic helpers -------------------------------------------------
# ---------------------------------------------------------------------------

def calculate_ratio(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """Return numerator / denominator (no rounding)."""
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero while computing ratio")
    return float(numerator) / float(denominator)


# ---------------------------------------------------------------------------
# Additional (mostly distractor) helpers -------------------------------------
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return an alphabetically-sorted list of company names present in the DB."""
    rows = _query_db("SELECT name FROM companies ORDER BY name ASC;")
    return [r[0] for r in rows]


def list_investment_types() -> List[str]:
    """Return all investment types available in the DB."""
    rows = _query_db("SELECT type_name FROM investment_types ORDER BY type_name ASC;")
    return [r[0] for r in rows]


def get_company_yearly_totals(company_name: str, year: int) -> float:
    """
    Sum all investment amounts for a given company and year – **not** needed for
    the main answer but might tempt a less disciplined agent.
    """
    c_id = get_company_id(company_name)
    rows = _query_db(
        "SELECT SUM(amount_million) FROM investments WHERE company_id = ? AND year = ?;",
        (c_id, year),
    )
    return float(rows[0][0] or 0.0)
