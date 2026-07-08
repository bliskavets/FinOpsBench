"""tools_augmented.py

A richer set of high-level helper tools that sit on top of the *augmented* synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.

The design principle is to expose **small, composable** operations rather than a
single all-knowing query.  This forces an agent to chain several tools together
(multi-hop) to derive the final answer.

Only *read-only* access to the database is provided; callers cannot execute
arbitrary SQL.
"""

from typing import List, Tuple, Optional, Dict
import sqlite3
import contextlib

DB_PATH = "synthetic_finance.db"  # default location; caller can override

###############################################################################
# Internal helpers (NOT exposed as tools)                                     #
###############################################################################

def _ro_conn(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a **read-only** SQLite connection to the finance DB."""
    path = db_path or DB_PATH
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)

###############################################################################
# Public tool functions                                                       #
###############################################################################

# ---------------------------------------------------------------------------
# 1. Fiscal-year level aggregate                                              
# ---------------------------------------------------------------------------

def get_total_debt_repurchase_cost(fiscal_year: int, db_path: Optional[str] = None) -> float:
    """
    Return the total debt-repurchase cost (in millions of USD) booked for the
    specified fiscal year.
    """
    query = "SELECT total_cost_mn FROM debt_repurchase_costs WHERE fiscal_year = ?;"
    with _ro_conn(db_path) as conn, contextlib.closing(conn.cursor()) as cur:
        row = cur.execute(query, (fiscal_year,)).fetchone()
        if row is None:
            raise ValueError(f"No aggregate debt-repurchase record found for FY{fiscal_year}.")
        return row[0]

# ---------------------------------------------------------------------------
# 2. Component catalogue                                                      
# ---------------------------------------------------------------------------

def list_all_cost_components(db_path: Optional[str] = None) -> List[str]:
    """
    Return **all** distinct cost-component names known to the system, ordered
    alphabetically.  Useful for discovery.
    """
    query = "SELECT name FROM cost_components ORDER BY name ASC;"
    with _ro_conn(db_path) as conn, contextlib.closing(conn.cursor()) as cur:
        return [r[0] for r in cur.execute(query)]

# ---------------------------------------------------------------------------
# 3. Fiscal-year breakdown                                                    
# ---------------------------------------------------------------------------

def list_components_for_fiscal_year(fiscal_year: int, db_path: Optional[str] = None) -> List[str]:
    """
    Return a list of cost-component *names* that had **non-zero** amounts in the
    given fiscal year.  Order is alphabetical.
    """
    query = (
        "SELECT c.name "
        "FROM debt_repurchase_breakdown b "
        "JOIN cost_components c ON c.component_id = b.component_id "
        "WHERE b.fiscal_year = ? AND b.amount_mn <> 0 "
        "ORDER BY c.name ASC;"
    )
    with _ro_conn(db_path) as conn, contextlib.closing(conn.cursor()) as cur:
        return [r[0] for r in cur.execute(query, (fiscal_year,))]

# ---------------------------------------------------------------------------
# 4. Single component amount                                                  
# ---------------------------------------------------------------------------

def get_component_amount(
    fiscal_year: int, component_name: str, db_path: Optional[str] = None
) -> float:
    """
    Return the amount (in millions of USD) attributed to `component_name` in the
    specified fiscal year.
    """
    query = (
        "SELECT b.amount_mn "
        "FROM debt_repurchase_breakdown b "
        "JOIN cost_components c ON c.component_id = b.component_id "
        "WHERE b.fiscal_year = ? AND c.name = ?;"
    )
    with _ro_conn(db_path) as conn, contextlib.closing(conn.cursor()) as cur:
        row = cur.execute(query, (fiscal_year, component_name)).fetchone()
        if row is None:
            raise ValueError(
                f"No amount found for component '{component_name}' in FY{fiscal_year}."
            )
        return row[0]

# ---------------------------------------------------------------------------
# 5. Full fiscal-year breakdown (convenience)                                 
# ---------------------------------------------------------------------------

def get_breakdown_for_fiscal_year(
    fiscal_year: int, db_path: Optional[str] = None
) -> List[Tuple[str, float]]:
    """
    Return a list of tuples *(component_name, amount_mn)* for every cost
    component booked in the given fiscal year.
    """
    query = (
        "SELECT c.name, b.amount_mn "
        "FROM debt_repurchase_breakdown b "
        "JOIN cost_components c ON c.component_id = b.component_id "
        "WHERE b.fiscal_year = ? "
        "ORDER BY c.name ASC;"
    )
    with _ro_conn(db_path) as conn, contextlib.closing(conn.cursor()) as cur:
        return [(name, amt) for name, amt in cur.execute(query, (fiscal_year,))]

# ---------------------------------------------------------------------------
# 6. Distraction tools (unrelated to final answer)                            
# ---------------------------------------------------------------------------

def get_share_repurchase_cash_spent(fiscal_year: int, db_path: Optional[str] = None) -> float:
    """
    Return the cash (in millions USD) spent on share buy-backs in the given
    fiscal year.  This tool is **not** necessary for the target question but
    could appear attractive to an uninformed agent.
    """
    query = "SELECT cash_spent_mn FROM share_repurchase_activity WHERE fiscal_year = ?;"
    with _ro_conn(db_path) as conn, contextlib.closing(conn.cursor()) as cur:
        row = cur.execute(query, (fiscal_year,)).fetchone()
        if row is None:
            raise ValueError(f"No share-repurchase record for FY{fiscal_year}.")
        return row[0]


def get_debt_maturity_amount(
    fiscal_year: int, maturity_type: str, db_path: Optional[str] = None
) -> float:
    """
    Return the amount (in millions USD) of a particular debt maturity coming
    due in the specified fiscal year.  This is *noise* w.r.t. the main task.
    """
    query = (
        "SELECT amount_mn FROM debt_maturities "
        "WHERE fiscal_year = ? AND maturity_type = ?;"
    )
    with _ro_conn(db_path) as conn, contextlib.closing(conn.cursor()) as cur:
        row = cur.execute(query, (fiscal_year, maturity_type)).fetchone()
        if row is None:
            raise ValueError(
                f"No maturity record for '{maturity_type}' in FY{fiscal_year}."
            )
        return row[0]

###############################################################################
# Utility exposed list (helps agent frameworks introspect available tools)    #
###############################################################################

__all__ = [
    "get_total_debt_repurchase_cost",
    "list_all_cost_components",
    "list_components_for_fiscal_year",
    "get_component_amount",
    "get_breakdown_for_fiscal_year",
    "get_share_repurchase_cash_spent",
    "get_debt_maturity_amount",
]
