import sqlite3
from typing import List, Dict, Optional

"""
A richer set of abstractions on top of the augmented schema produced by
synthetic_db_generator_augmented.py.  The agent is NOT granted raw SQL
access; instead, it must navigate through these Python helpers that expose
only slice-of-interest information.

All amounts are expressed in *thousands* of U.S. dollars and are stored in
absolute values (positive integers) even if the original disclosure showed
negatives.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (private)
# ---------------------------------------------------------------------------

def _run_query(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tool functions that an agent can call
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return an alphabetically-sorted list of company names contained in the DB."""
    rows = _run_query("SELECT name FROM companies ORDER BY name ASC;")
    return [r["name"] for r in rows]


def get_company_id(company_name: str) -> Optional[int]:
    """Return the internal ID for a given company name (or None if absent)."""
    rows = _run_query("SELECT id FROM companies WHERE name = ?;", (company_name,))
    return rows[0]["id"] if rows else None


def get_reports_for_company(company_id: int,
                            report_type: Optional[str] = None,
                            start_year: Optional[int] = None,
                            end_year: Optional[int] = None) -> List[Dict]:
    """Return a list of reports matching the filters.

    Each element is a dict: {"report_id": int, "fiscal_year": int, "report_type": str}
    The list is ordered by fiscal_year ascending.
    """
    clauses = ["company_id = ?"]
    params: List = [company_id]
    if report_type is not None:
        clauses.append("report_type = ?")
        params.append(report_type)
    if start_year is not None:
        clauses.append("fiscal_year >= ?")
        params.append(start_year)
    if end_year is not None:
        clauses.append("fiscal_year <= ?")
        params.append(end_year)

    q = (
        "SELECT id AS report_id, fiscal_year, report_type "
        "FROM reports WHERE " + " AND ".join(clauses) + " ORDER BY fiscal_year ASC;"
    )
    rows = _run_query(q, tuple(params))
    return [{"report_id": r["report_id"], "fiscal_year": r["fiscal_year"], "report_type": r["report_type"]} for r in rows]


def get_depreciation_amount(report_id: int, category: str) -> Optional[int]:
    """Return the amount (thousands) for the specified category inside a report.
    If the category is missing, None is returned.
    """
    rows = _run_query(
        "SELECT amount_thousands FROM depreciation_records WHERE report_id = ? AND category = ?;",
        (report_id, category),
    )
    return rows[0]["amount_thousands"] if rows else None


def list_categories(report_id: int) -> List[str]:
    """Return all depreciation categories present within a given report."""
    rows = _run_query(
        "SELECT DISTINCT category FROM depreciation_records WHERE report_id = ? ORDER BY category ASC;",
        (report_id,),
    )
    return [r["category"] for r in rows]


def compute_difference(later_amount: int, earlier_amount: int) -> int:
    """Helper to compute the increase between two amounts (later − earlier)."""
    return later_amount - earlier_amount
