"""tools_augmented.py – Higher-level helper functions for the augmented database

The module exposes **tool functions** that a reasoning agent can call to
retrieve information about benefit-plan contributions without writing SQL.
Only the functions whose name does *not* start with an underscore are
considered tools – all the rest are internal helpers.

All monetary amounts are expressed in *thousands* of US dollars, exactly as
stored in the underlying SQLite database (synthetic_finance.db).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")  # expected default name

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _query_rows(sql: str, params: Tuple) -> List[Tuple]:
    """Run a read-only SQL query and return all rows.

    This helper encapsulates the DB connection boilerplate so that the public
    tool functions remain short and clear.  Never expose this directly.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

# 1) COMPANY-LEVEL HELPERS ---------------------------------------------------

def get_company_id_by_name(company_name: str) -> int:
    """Return the *company_id* for the given company name.

    If the company cannot be found the function returns 0 (zero)."""
    rows = _query_rows(
        "SELECT company_id FROM companies WHERE name = ?", (company_name,)
    )
    return rows[0]["company_id"] if rows else 0


def list_company_plans(company_id: int, category_filter: str | None = None) -> List[Dict]:
    """List all benefit plans that belong to a company.

    Parameters
    ----------
    company_id : int
        The primary-key identifier of the company (see `get_company_id_by_name`).
    category_filter : str | None, default None
        If provided, only plans whose *category* matches the filter are
        returned (e.g. "multi_employer", "non_qualified").

    Returns
    -------
    List[Dict]
        Each dict contains: {"plan_id": int, "short_name": str, "category": str}
    """
    if category_filter is None:
        sql = "SELECT plan_id, short_name, category FROM benefit_plans WHERE company_id = ?"
        params = (company_id,)
    else:
        sql = (
            "SELECT plan_id, short_name, category FROM benefit_plans "
            "WHERE company_id = ? AND category = ?"
        )
        params = (company_id, category_filter)
    rows = _query_rows(sql, params)
    return [{"plan_id": r["plan_id"], "short_name": r["short_name"], "category": r["category"]} for r in rows]


def get_plan_id(company_id: int, plan_short_name: str) -> int:
    """Return plan_id for a company given the human-readable short name.

    Returns 0 if not found."""
    rows = _query_rows(
        """
        SELECT plan_id FROM benefit_plans
        WHERE company_id = ? AND short_name = ?
        """,
        (company_id, plan_short_name),
    )
    return rows[0]["plan_id"] if rows else 0


# 2) CONTRIBUTION DATA -------------------------------------------------------

def get_contribution_amount_thousand(plan_id: int, year: int) -> int:
    """Return the contribution amount for a plan and year (in thousands)."""
    rows = _query_rows(
        """
        SELECT amount_thousand FROM contributions
        WHERE plan_id = ? AND year = ?
        """,
        (plan_id, year),
    )
    return rows[0]["amount_thousand"] if rows else 0


def list_yearly_contributions_for_plan(plan_id: int) -> Dict[int, int]:
    """Return {year: amount_thousand} for all years that exist for the plan."""
    rows = _query_rows(
        "SELECT year, amount_thousand FROM contributions WHERE plan_id = ? ORDER BY year",
        (plan_id,),
    )
    return {r["year"]: r["amount_thousand"] for r in rows}


# 3) AGGREGATE (COMPANY-LEVEL) CONTRIBUTIONS --------------------------------

def get_multi_employer_total_for_company_year(company_id: int, year: int) -> int:
    """Return the *aggregate* multi-employer contributions for a company & year.

    The figure is pulled from the dedicated `aggregate_contributions` table,
    which stores the total across all multi-employer benefit plans.
    Returns 0 if the row is missing."""
    rows = _query_rows(
        """
        SELECT total_amount_thousand FROM aggregate_contributions
        WHERE company_id = ? AND year = ?
        """,
        (company_id, year),
    )
    return rows[0]["total_amount_thousand"] if rows else 0


# 4) QUALITY-OF-LIFE SHORTCUTS (provide partial information) ----------------

def list_available_years_for_company(company_id: int) -> List[int]:
    """Return a sorted list of years for which contribution data exist."""
    rows = _query_rows(
        "SELECT DISTINCT year FROM contributions c JOIN benefit_plans p ON c.plan_id = p.plan_id WHERE p.company_id = ?",
        (company_id,),
    )
    return sorted({r["year"] for r in rows})


def get_company_names() -> List[str]:
    """Return the names of all companies present in the database."""
    rows = _query_rows("SELECT name FROM companies ORDER BY name", ())
    return [r["name"] for r in rows]
