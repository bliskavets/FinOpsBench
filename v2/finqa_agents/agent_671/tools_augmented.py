import os
import sqlite3
from typing import List, Tuple, Optional, Dict, Any

"""
Augmented Toolset for the Synthetic Finance Environment
-------------------------------------------------------
The functions below provide *indirect* access to the underlying SQLite database
(`synthetic_finance.db`).  Each helper is deliberately narrow in scope so that
an LLM agent must chain several calls together to reach the final answer.  In
addition, a handful of extra tools expose distracting (but realistic) pieces of
information that are *not* necessary for the target question, thereby
increasing the difficulty of the reasoning task.
"""

###############################################################################
# Internal helpers                                                            #
###############################################################################
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _assert_db_exists():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"The database file '{DB_PATH}' does not exist. "
            "Run synthetic_db_generator_augmented.py first to create it."
        )


def _fetch_all(query: str, params: Tuple[Any, ...] = ()) -> List[tuple]:
    """Utility that executes *query* and returns all rows."""
    _assert_db_exists()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_one(query: str, params: Tuple[Any, ...] = ()) -> Optional[tuple]:
    """Executes *query* and returns a single row (or ``None``)."""
    rows = _fetch_all(query, params)
    return rows[0] if rows else None

###############################################################################
# Primary tools useful for answering the *share-grant* question              #
###############################################################################

def list_stock_plan_names() -> List[str]:
    """Return all available stock-compensation plan names in alphabetical order."""
    rows = _fetch_all("SELECT plan_name FROM stock_plans ORDER BY plan_name ASC;")
    return [r[0] for r in rows]


def get_plan_id_by_name(plan_name: str) -> Optional[int]:
    """Map a *plan_name* to its numeric ``plan_id``.

    Returns ``None`` if the specified plan doesn't exist.
    """
    row = _fetch_one(
        "SELECT plan_id FROM stock_plans WHERE plan_name = ?;", (plan_name,)
    )
    return row[0] if row else None


def list_years_with_grants(plan_id: int, start_year: int, end_year: int) -> List[int]:
    """List every fiscal year (ascending) between *start_year* and *end_year*
    (inclusive) where the given *plan_id* recorded a **non-NULL**
    ``shares_granted`` value.
    """
    rows = _fetch_all(
        """
        SELECT year
          FROM annual_share_activity
         WHERE plan_id = ?
           AND year BETWEEN ? AND ?
           AND shares_granted IS NOT NULL
         ORDER BY year ASC;
        """,
        (plan_id, start_year, end_year),
    )
    return [r[0] for r in rows]


def get_shares_granted(plan_id: int, year: int) -> Optional[int]:
    """Return the number of *shares_granted* for (*plan_id*, *year*).  Returns
    ``None`` if that combination is absent or the value is ``NULL``.
    """
    row = _fetch_one(
        """
        SELECT shares_granted
          FROM annual_share_activity
         WHERE plan_id = ? AND year = ?;
        """,
        (plan_id, year),
    )
    return row[0] if row and row[0] is not None else None

###############################################################################
# Distractor / supplementary tools (not needed for the correct path)         #
###############################################################################

def get_company_financials(year: int) -> Optional[Dict[str, float]]:
    """Return a dictionary with ``revenue`` and ``net_income`` for *year*.
    Returns ``None`` if the year is missing.
    """
    row = _fetch_one(
        "SELECT revenue, net_income FROM company_financials WHERE fiscal_year = ?;",
        (year,),
    )
    if not row:
        return None
    return {"revenue": row[0], "net_income": row[1]}


def get_shares_sold(plan_id: int, year: int) -> Optional[int]:
    """Return the *shares_sold* figure for (*plan_id*, *year*).  Mostly noise."""
    row = _fetch_one(
        """
        SELECT shares_sold
          FROM annual_share_activity
         WHERE plan_id = ? AND year = ?;
        """,
        (plan_id, year),
    )
    return row[0] if row and row[0] is not None else None


# The exported names constitute the public toolset available to the agent
__all__ = [
    "list_stock_plan_names",
    "get_plan_id_by_name",
    "list_years_with_grants",
    "get_shares_granted",
    "get_company_financials",
    "get_shares_sold",
]
