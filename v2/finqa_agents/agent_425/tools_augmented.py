import sqlite3
from typing import List, Dict, Tuple

"""
Augmented Tools on top of the synthetic_finance.db (multi-table schema).
Each public function below is intended to be exposed to an LLM-agent as a
high-level, *read-only* capability – no direct SQL access for the agent.
All heavy-lifting SQL stays internal so that an agent must compose several
calls to accomplish the end goal.

NOTE: These tools purposefully offer overlapping or partial information in
order to encourage multi-hop reasoning and to introduce potential
"decoy" paths.  Only a subset is actually necessary to compute the final
answer, yet every tool returns genuine data from the underlying DB.
"""

DB_PATH = "synthetic_finance.db"  # Default location used by the generator


# ---------------------------------------------------------------------------
# Internal helper (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple = ()) -> List[tuple]:
    """Execute a read-only query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tool functions (exposed to the agent)
# ---------------------------------------------------------------------------

def list_available_fiscal_years() -> List[int]:
    """Return all fiscal years that have a financial report in the DB."""
    rows = _run_query("SELECT fiscal_year FROM financial_reports ORDER BY fiscal_year;")
    return [r[0] for r in rows]


def get_report_details_by_year(year: int) -> Dict[str, str]:
    """Given a fiscal year, return the report metadata as a dict containing:
       {"report_id": int, "created_ts": str}
       Raises ValueError if the year is not present.
    """
    rows = _run_query(
        "SELECT report_id, created_ts FROM financial_reports WHERE fiscal_year = ?;",
        (year,),
    )
    if not rows:
        raise ValueError(f"No financial report found for year {year}.")
    rid, ts = rows[0]
    return {"report_id": rid, "created_ts": ts}


def list_expense_category_names() -> List[str]:
    """Return all expense category names available in the database."""
    rows = _run_query("SELECT name FROM expense_categories ORDER BY name;")
    return [r[0] for r in rows]


def get_category_id_by_name(category_name: str) -> int:
    """Translate a human-readable category name into its internal ID.
       Raises ValueError if the category is unknown.
    """
    rows = _run_query(
        "SELECT category_id FROM expense_categories WHERE name = ?;",
        (category_name,),
    )
    if not rows:
        raise ValueError(f"Unknown expense category: {category_name}")
    return rows[0][0]


def get_line_item_amount(report_id: int, category_id: int) -> int:
    """Return the amount (in millions) recorded for a specific (report, category)
       pair. Raises ValueError if the combination is missing.
    """
    rows = _run_query(
        """
        SELECT amount_million
          FROM expense_line_items
         WHERE report_id = ? AND category_id = ?;
        """,
        (report_id, category_id),
    )
    if not rows:
        raise ValueError(
            f"No line-item found for report_id={report_id}, category_id={category_id}."
        )
    return rows[0][0]


def list_all_line_items_for_year(year: int) -> List[Tuple[str, int]]:
    """Return a list of (category_name, amount_million) for every line-item
       belonging to the specified fiscal year. Useful for exploratory
       scenarios, but not strictly needed for the shortest solution path.
    """
    rows = _run_query(
        """
        SELECT ec.name, eli.amount_million
          FROM financial_reports fr
          JOIN expense_line_items eli ON eli.report_id = fr.report_id
          JOIN expense_categories ec   ON ec.category_id = eli.category_id
         WHERE fr.fiscal_year = ?
         ORDER BY ec.name;
        """,
        (year,),
    )
    return [(name, amt) for name, amt in rows]


def get_average_expense_for_category_across_years(category_name: str) -> float:
    """Return the arithmetic average (mean) of a category's expenses across all
       years. This tool is a *decoy*; it is unrelated to the final answer but
       provides genuine data that might attract inattentive agents.
    """
    cid = get_category_id_by_name(category_name)
    rows = _run_query(
        "SELECT AVG(amount_million) FROM expense_line_items WHERE category_id = ?;",
        (cid,),
    )
    return float(rows[0][0]) if rows and rows[0][0] is not None else 0.0
