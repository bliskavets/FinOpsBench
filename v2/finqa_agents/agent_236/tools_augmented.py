import sqlite3
from typing import List, Dict, Any, Tuple

"""
A richer set of high-level helper tools, built on top of the augmented
synthetic_finance.db produced in step 5.

Agents are NOT given direct SQL access – they must invoke these abstractions.
Only a subset of the tools is actually required to solve the target question;
several extras are intentionally included as potential distractions.
"""

DB_PATH = "synthetic_finance.db"

# -------------------------------------------------------------------------
# Internal low-level helper (not exposed as a tool)
# -------------------------------------------------------------------------

def _query_db(query: str, params: Tuple[Any, ...] = ()) -> List[tuple]:
    """Run a read-only SQL query against the SQLite DB and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# -------------------------------------------------------------------------
# Core tools that are genuinely useful for answering the question
# -------------------------------------------------------------------------

def list_available_fiscal_years() -> List[int]:
    """Return every fiscal year for which *any* valuation data exists."""
    rows = _query_db("SELECT year FROM fiscal_year ORDER BY year;")
    return [r[0] for r in rows]


def list_valuation_metric_names() -> List[str]:
    """Return all valuation metric names (e.g. 'beginning balance')."""
    rows = _query_db("SELECT name FROM valuation_metric ORDER BY name;")
    return [r[0] for r in rows]


def get_metric_value_for_year(year: int, metric_name: str) -> int:
    """Return the numeric amount (in thousands) for a given metric / year.

    Example usage:
        get_metric_value_for_year(2016, "beginning balance")  --> 506127
    """
    rows = _query_db(
        """
        SELECT vv.amount
        FROM valuation_value AS vv
        JOIN fiscal_year       AS fy  ON fy.id  = vv.fiscal_year_id
        JOIN valuation_metric  AS vm  ON vm.id  = vv.metric_id
        WHERE fy.year = ? AND LOWER(vm.name) = LOWER(?)
        LIMIT 1;
        """,
        (year, metric_name),
    )
    if not rows:
        raise ValueError(f"No value found for year {year} / metric '{metric_name}'")
    return rows[0][0]

# -------------------------------------------------------------------------
# Supplementary / distraction tools (NOT required for the correct plan)
# -------------------------------------------------------------------------

def get_nol_balances_for_year(year: int) -> Dict[str, int]:
    """Return a mapping of jurisdiction -> NOL balance for the selected year."""
    rows = _query_db(
        """
        SELECT nb.jurisdiction, nb.amount
        FROM nol_balances AS nb
        JOIN fiscal_year  AS fy ON fy.id = nb.fiscal_year_id
        WHERE fy.year = ?;
        """,
        (year,),
    )
    return {jur: amt for jur, amt in rows}


def get_stock_comp_expense_for_plan(year: int, plan_name: str) -> int:
    """Retrieve stock-based compensation expense for a specific plan & year.

    Although enticing, this information is *not* useful for the valuation
    allowance question – it exists purely as a red herring.
    """
    rows = _query_db(
        """
        SELECT sce.expense_amount
        FROM stock_comp_expense AS sce
        JOIN fiscal_year       AS fy ON fy.id = sce.fiscal_year_id
        WHERE fy.year = ? AND LOWER(sce.plan_name) = LOWER(?)
        LIMIT 1;
        """,
        (year, plan_name),
    )
    if not rows:
        raise ValueError(f"No stock-comp data for year {year} plan '{plan_name}'")
    return rows[0][0]

# -------------------------------------------------------------------------
# Convenience aggregation helpers (optional for agents; not essential)
# -------------------------------------------------------------------------

def compute_max_metric_between_years(start_year: int, end_year: int, metric_name: str) -> int:
    """Return the highest value of a metric in the inclusive year range."""
    years = [y for y in list_available_fiscal_years() if start_year <= y <= end_year]
    if not years:
        raise ValueError("No fiscal years found in requested range")
    return max(get_metric_value_for_year(y, metric_name) for y in years)
