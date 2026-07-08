"""tools_augmented.py – helper functions ("tools") that expose
business-level queries against the *augmented* synthetic_finance.db.

Every function is meant to be callable by an LLM agent through the
smol-agents Tool interface.  Each tool is deliberately small in scope so
that an agent has to chain several calls to reach the final answer.
Irrelevant / distracting tools are also provided – they work, but they
are **not** required for the optimal solution.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Any, Tuple

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (NOT exposed as a tool – internal only)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Tuple | list = ()) -> List[sqlite3.Row]:
    """Run a read-only query and return the rows with name-based access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Tool definitions – each public function below is a *tool*
# ---------------------------------------------------------------------------

def list_companies_by_type(company_type: str) -> List[Dict[str, Any]]:
    """Return basic information (id & name) for every company whose
    `company_type` matches the supplied value (case-insensitive).  Typical
    types are "successor", "predecessor", or "competitor".
    """
    rows = _query_db(
        """
        SELECT id, name
        FROM companies
        WHERE LOWER(company_type) = LOWER(?)
        ORDER BY id
        """,
        (company_type,),
    )
    return [{"id": row["id"], "name": row["name"]} for row in rows]


def get_fiscal_years_for_company(company_id: int) -> List[int]:
    """Given a `company_id`, list every fiscal year for which we have a
    recorded fiscal period.  The years are returned in ascending order.
    """
    rows = _query_db(
        """
        SELECT DISTINCT fiscal_year
        FROM fiscal_periods
        WHERE company_id = ?
        ORDER BY fiscal_year
        """,
        (company_id,),
    )
    return [row["fiscal_year"] for row in rows]


def get_period_id_for_company_year(company_id: int, fiscal_year: int) -> int:
    """Return the *period_id* that corresponds to the given company and fiscal
    year.  Raises a ValueError if no such record exists.
    """
    rows = _query_db(
        """
        SELECT id
        FROM fiscal_periods
        WHERE company_id = ? AND fiscal_year = ?
        LIMIT 1
        """,
        (company_id, fiscal_year),
    )
    if not rows:
        raise ValueError(f"No fiscal period for company_id={company_id} year={fiscal_year}")
    return rows[0]["id"]


def list_lifo_entries_for_period(period_id: int) -> List[Dict[str, Any]]:
    """Return *all* LIFO entries that belong to the supplied `period_id`.
    Each element is a dict with keys: `amount_million` and `entry_kind`.
    The list may include provisions, credits, or misc adjustments.
    """
    rows = _query_db(
        """
        SELECT amount_million, entry_kind
        FROM lifo_provisions
        WHERE period_id = ?
        """,
        (period_id,),
    )
    return [{"amount_million": row["amount_million"], "entry_kind": row["entry_kind"]} for row in rows]


def get_provision_amount_for_period(period_id: int) -> float:
    """Return the *provision* value (positive number representing the charge)
    for the given period.  If multiple provision rows exist they are summed.
    Adjustments and credits are ignored.
    """
    rows = _query_db(
        """
        SELECT SUM(amount_million) AS total
        FROM lifo_provisions
        WHERE period_id = ? AND entry_kind = 'provision'
        """,
        (period_id,),
    )
    total = rows[0]["total"]
    if total is None:
        raise ValueError(f"No LIFO provision rows found for period_id={period_id}")
    return float(total)

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not needed for the optimal chain)
# ---------------------------------------------------------------------------


def list_other_cost_categories(period_id: int) -> List[str]:
    """Return the names of *other* cost categories (warehouse, freight, etc.)
    that were booked in the same period.  This information is irrelevant to
    the LIFO question but might look tempting.
    """
    rows = _query_db(
        """
        SELECT DISTINCT category FROM other_costs WHERE period_id = ? ORDER BY category
        """,
        (period_id,),
    )
    return [row["category"] for row in rows]


def get_total_other_costs(period_id: int) -> float:
    """Return the *total* of all non-LIFO cost categories for the period.
    This is an intentionally irrelevant metric supplied as a red herring.
    """
    rows = _query_db(
        """
        SELECT SUM(amount_million) AS total FROM other_costs WHERE period_id = ?
        """,
        (period_id,),
    )
    return float(rows[0]["total"] or 0.0)
