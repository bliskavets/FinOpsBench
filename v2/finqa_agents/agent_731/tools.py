import sqlite3
from typing import Dict, List

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper — *not* a tool, just an internal utility for safe DB access
# ---------------------------------------------------------------------------

def _fetch_rows(query: str, params: tuple) -> List[tuple]:
    """Internal helper that executes a read-only SQL query and returns the rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_contribution_amount_for_plan(year: int, plan_name: str) -> int:
    """Return the contribution amount (in thousands) for the specified plan and year.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2017).
    plan_name : str
        Exact name of the plan (e.g. "pension plan", "health plan").

    Returns
    -------
    int
        Contribution amount expressed in thousands of dollars. If the plan is
        not found for the given year, returns 0.
    """
    rows = _fetch_rows(
        """
        SELECT amount_thousands
        FROM plan_contributions
        WHERE year = ? AND plan_name = ?
        """,
        (year, plan_name),
    )
    return rows[0][0] if rows else 0


def list_available_plans(year: int) -> List[str]:
    """Return a list of all plan names that have contribution records for a year."""
    rows = _fetch_rows(
        """
        SELECT plan_name FROM plan_contributions WHERE year = ?
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_total_contributions_for_year(year: int, include_aggregate_row: bool = True) -> int:
    """Return the total amount (in thousands) contributed across *all* plans for a year.

    By default the function first checks if there is an aggregate row named
    "total plan contributions" for the requested year. If such row exists and
    `include_aggregate_row` is True, it is returned directly. Otherwise the
    total is computed as the sum of every individual plan's amount.
    """
    if include_aggregate_row:
        aggregate = get_contribution_amount_for_plan(year, "total plan contributions")
        if aggregate:
            return aggregate

    rows = _fetch_rows(
        """
        SELECT amount_thousands
        FROM plan_contributions
        WHERE year = ? AND plan_name != 'total plan contributions'
        """,
        (year,),
    )
    return sum(r[0] for r in rows)