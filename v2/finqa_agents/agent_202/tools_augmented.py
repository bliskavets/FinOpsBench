import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

# ---------------------------------------------------------------------------
# Location of the **augmented** synthetic database generated in step 5
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Internal helpers (not exposed to the agent)                                 #
###############################################################################

def _query_scalar(query: str, params: Tuple = ()) -> Union[int, float]:
    """Run *query* (expected to yield a single value) and return that value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("Query returned no results: " + query)
        return row[0]


def _query_list(query: str, params: Tuple = ()) -> List[Tuple]:
    """Return the full list of rows for *query*."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public-facing tools                                                         #
###############################################################################

def list_all_expense_categories() -> List[str]:
    """Return the names of all expense categories tracked in the system."""
    rows = _query_list("SELECT name FROM expense_categories ORDER BY name")
    return [r[0] for r in rows]


def get_yearly_total_for_expense_category(year: int, category_name: str) -> int:
    """Return the TOTAL amount (sum of all 12 months) booked to *category_name*
    for the specified fiscal *year*.
    """
    return _query_scalar(
        """
        SELECT SUM(me.amount)
        FROM monthly_expenses me
        JOIN expense_categories ec   ON ec.id  = me.category_id
        JOIN fiscal_years      fy   ON fy.id  = me.fiscal_year_id
        WHERE fy.year = ? AND ec.name = ?
        """,
        (year, category_name),
    )


def get_yearly_total_tax_benefit_for_category(year: int, category_name: str) -> int:
    """Return the TOTAL tax benefit associated with *category_name* for *year*."""
    return _query_scalar(
        """
        SELECT SUM(tb.amount)
        FROM monthly_tax_benefits tb
        JOIN expense_categories ec ON ec.id = tb.category_id
        JOIN fiscal_years fy       ON fy.id = tb.fiscal_year_id
        WHERE fy.year = ? AND ec.name = ?
        """,
        (year, category_name),
    )


def get_monthly_breakdown(year: int, category_name: str) -> List[int]:
    """Return a list with 12 integers – the month-by-month breakdown of the
    specified *category_name* for *year*.

    NOTE: This tool is often more granular than what is needed to answer
    high-level questions but can be useful for debugging trends.
    """
    rows = _query_list(
        """
        SELECT me.month, me.amount
        FROM monthly_expenses me
        JOIN expense_categories ec ON ec.id = me.category_id
        JOIN fiscal_years fy       ON fy.id = me.fiscal_year_id
        WHERE fy.year = ? AND ec.name = ?
        ORDER BY me.month
        """,
        (year, category_name),
    )
    if not rows:
        raise ValueError("No data for given year/category combination.")
    # rows are (month, amount); we only need the amount in order.
    return [amt for (_m, amt) in rows]


def calculate_effective_tax_rate(expense: int, tax_benefit: int) -> float:
    """Compute (tax_benefit / expense) * 100 and round to a single decimal."""
    if expense == 0:
        raise ValueError("Expense cannot be zero when calculating tax rate.")
    return round((tax_benefit / expense) * 100, 1)
