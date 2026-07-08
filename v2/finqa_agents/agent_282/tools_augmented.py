import sqlite3
from typing import List, Tuple

"""
tools_augmented.py
------------------
A richer, more fine-grained tool set that works with the augmented
`synthetic_finance.db` schema produced by `synthetic_db_generator_augmented.py`.
The tools purposely expose multiple, differently-granular entry points so that
an LLM may choose an incorrect shortcut (e.g., using the pre-computed FY row
which is *wrong* for the target category) or follow the correct, multi-step
route of summing quarterly figures first and then computing the percentage
increase.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exported)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


def _get_category_id(name: str) -> int:
    rows = _query_db("SELECT id FROM expense_category WHERE name = ?;", (name,))
    if not rows:
        raise ValueError(f"Unknown expense category: {name}")
    return int(rows[0][0])


def _get_fiscal_year_id(calendar_year: int) -> int:
    rows = _query_db(
        "SELECT id FROM fiscal_year WHERE calendar_year = ?;", (calendar_year,)
    )
    if not rows:
        raise ValueError(f"Unknown fiscal year: {calendar_year}")
    return int(rows[0][0])

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_expense_categories() -> List[str]:
    """Return the list of all available expense category names."""
    rows = _query_db("SELECT name FROM expense_category ORDER BY name ASC;")
    return [r[0] for r in rows]


def list_available_years_for_category(category_name: str) -> List[int]:
    """Return calendar years that have *any* data for the given category."""
    cid = _get_category_id(category_name)
    rows = _query_db(
        """
        SELECT fy.calendar_year
          FROM expense AS e
          JOIN fiscal_year AS fy ON fy.id = e.fiscal_year_id
         WHERE e.category_id = ?
         GROUP BY fy.calendar_year
         ORDER BY fy.calendar_year
        """,
        (cid,),
    )
    return [int(r[0]) for r in rows]


def get_quarterly_expenses(category_name: str, year: int) -> List[Tuple[str, float]]:
    """Return (period, amount) tuples for Q1–Q4 for the chosen category & year."""
    cid = _get_category_id(category_name)
    yid = _get_fiscal_year_id(year)
    rows = _query_db(
        """
        SELECT period, amount_millions
          FROM expense
         WHERE category_id = ? AND fiscal_year_id = ? AND period IN ('Q1','Q2','Q3','Q4')
         ORDER BY CASE period WHEN 'Q1' THEN 1 WHEN 'Q2' THEN 2 WHEN 'Q3' THEN 3 WHEN 'Q4' THEN 4 END
        """,
        (cid, yid),
    )
    if not rows:
        raise ValueError("No quarterly data found for the specified inputs.")
    return [(r[0], float(r[1])) for r in rows]


def get_fiscal_year_expense_raw(category_name: str, year: int) -> float:
    """
    Return the *stored* FY (full-year) amount for the category & year.
    NOTE: For certain categories (e.g., contingent_rent) this value might be
    intentionally inaccurate. This function exists mainly as a potential
    distraction.
    """
    cid = _get_category_id(category_name)
    yid = _get_fiscal_year_id(year)
    rows = _query_db(
        "SELECT amount_millions FROM expense WHERE category_id = ? AND fiscal_year_id = ? AND period = 'FY';",
        (cid, yid),
    )
    if not rows:
        raise ValueError("No FY record found for given category & year.")
    return float(rows[0][0])


def sum_amounts(amounts: List[float]) -> float:
    """Utility tool: sum a list of numeric values with proper rounding."""
    return round(sum(amounts), 4)


def compute_percentage_increase(old_value: float, new_value: float) -> str:
    """Return percentage increase formatted as human-readable string."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero base.")
    pct = (new_value - old_value) / old_value * 100.0
    return (f"{int(round(pct))}%" if abs(pct - round(pct)) < 1e-6 else f"{pct:.2f}%")

# An extra distractor tool ---------------------------------------------------

def get_random_marketing_expense_sample(year: int) -> float:
    """
    Return the *FY* marketing expense for a given year.  Completely irrelevant
    to the main question but tempting because it is simple and present.
    """
    return get_fiscal_year_expense_raw("marketing", year)

# Export list ----------------------------------------------------------------
__all__ = [
    "list_expense_categories",
    "list_available_years_for_category",
    "get_quarterly_expenses",
    "get_fiscal_year_expense_raw",
    "sum_amounts",
    "compute_percentage_increase",
    "get_random_marketing_expense_sample",
]