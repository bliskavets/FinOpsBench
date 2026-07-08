"""tools_augmented.py – Public toolset for the *augmented* synthetic finance DB
--------------------------------------------------------------------------
Each function below is a *tool* that the language-model agent can invoke.  A
thin abstraction layer hides the underlying SQL so that the agent reasons in
business terms (company, metric, year) rather than SQL syntax.

Only a subset of the tools is required to solve the task (percentage change
in *Net Revenue* between 2016 and 2017 for Entergy Corporation).  The rest
serve as decoys or provide peripheral detail to lengthen the reasoning path.
"""
from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

_DB_PATH = "synthetic_finance.db"  # default; test harness can override

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = (), db_path: Optional[str] = None):
    """Run a query and return *all* rows as produced by ``cursor.fetchall()``."""
    path = db_path or _DB_PATH
    conn = sqlite3.connect(path)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetchone(query: str, params: tuple = (), db_path: Optional[str] = None):
    """Run a query that is expected to yield exactly one row / value."""
    rows = _fetchall(query, params, db_path)
    if not rows:
        raise ValueError("No result returned for the given parameters.")
    if len(rows) > 1:
        raise ValueError("Expected a single row but got multiple.")
    return rows[0]

# ---------------------------------------------------------------------------
# Public tool functions exposed to the agent
# ---------------------------------------------------------------------------

def search_companies(keyword: str, db_path: Optional[str] = None) -> List[str]:
    """
    Search for companies that *contain* the given keyword (case-insensitive).

    Returns a list of matching company names.  Helpful when the exact legal
    name is unknown.
    """
    pattern = f"%{keyword.lower()}%"
    rows = _fetchall(
        "SELECT name FROM company WHERE LOWER(name) LIKE ?", (pattern,), db_path
    )
    return [r[0] for r in rows]


def get_company_id(company_name: str, db_path: Optional[str] = None) -> int:
    """
    Retrieve the internal numeric ID for the specified company.

    Many other tools use the *company_id* foreign-key, so this is a common
    first step in multi-hop workflows.
    """
    (cid,) = _fetchone(
        "SELECT id FROM company WHERE name = ?", (company_name,), db_path
    )
    return int(cid)


def list_available_metrics(company_id: int, db_path: Optional[str] = None) -> List[str]:
    """
    List the names of all financial metrics stored for a company (e.g. *Net
    Revenue*, *EBITDA*).
    """
    rows = _fetchall(
        """
        SELECT DISTINCT fm.name
        FROM financial_metric fm
        JOIN yearly_financial yf ON yf.metric_id = fm.id
        WHERE yf.company_id = ?
        ORDER BY fm.name
        """,
        (company_id,),
        db_path,
    )
    return [r[0] for r in rows]


def get_metric_value(
    company_id: int, metric_name: str, year: int, db_path: Optional[str] = None
) -> float:
    """
    Fetch the *amount* (in millions USD) for a given (company, metric, year).

    Parameters
    ----------
    company_id : int
        Primary-key from ``company`` table (obtain via ``get_company_id``).
    metric_name : str
        Human-readable financial metric name (e.g. "Net Revenue").
    year : int
        Fiscal year of interest.
    """
    query = """
        SELECT yf.amount
        FROM yearly_financial yf
        JOIN financial_metric fm ON fm.id = yf.metric_id
        WHERE yf.company_id = ? AND fm.name = ? AND yf.year = ?
    """
    (amount,) = _fetchone(query, (company_id, metric_name, year), db_path)
    return float(amount)


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """
    Compute percentage change: ``((new − old) / old) × 100``.

    A convenience utility so the agent need not re-derive the formula.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# Supplementary / distracting tools (not required but available)
# ---------------------------------------------------------------------------

def get_revenue_components(
    company_id: int, year: int, db_path: Optional[str] = None
) -> List[Tuple[str, float]]:
    """
    Return the detailed *revenue components* recorded for a given year.

    Each tuple contains ``(component_name, amount_in_millions)``.  Mostly
    helpful for drilling into why revenue changed, but **not** necessary to
    answer the headline percentage change.
    """
    rows = _fetchall(
        """
        SELECT component_name, amount
        FROM revenue_component
        WHERE company_id = ? AND year = ?
        ORDER BY component_name
        """,
        (company_id, year),
        db_path,
    )
    return [(r[0], float(r[1])) for r in rows]


def explain_component(component_name: str, db_path: Optional[str] = None) -> str:
    """
    Provide a textual description of a revenue component name, if available.
    """
    row = _fetchall(
        "SELECT description FROM component_reference WHERE component_name = ?",
        (component_name,),
        db_path,
    )
    return row[0][0] if row else "No description found."
