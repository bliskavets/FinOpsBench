"""tools_augmented.py
This module exposes **high-level** helper functions ("tools") that an LLM
agent can call in order to reason about the percentage change in R&D
expenses between 2015 and 2016.  The helpers wrap the underlying SQLite
DB produced by *synthetic_db_generator_augmented.py* so that the agent does
NOT need to know SQL.  A few distraction helpers are also provided.
"""

import sqlite3
from typing import List, Tuple, Union

DB_PATH = "synthetic_finance.db"  # the DB is (over)written by the generator script

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[Tuple]:
    """Return *all* rows for a query (internal use only)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetchone(query: str, params: tuple = ()) -> Union[Tuple, None]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Functional tools exposed to the agent
# ---------------------------------------------------------------------------

def list_departments() -> List[str]:
    """Return a list of *department codes* (e.g. ["RD", "MKT", ...]) sorted ASC."""
    rows = _fetchall("SELECT dept_code FROM departments ORDER BY dept_code ASC;")
    return [r[0] for r in rows]


def get_department_name(dept_code: str) -> str:
    """Given a department *code* (e.g. "RD") return its human-readable name."""
    row = _fetchone(
        "SELECT dept_name FROM departments WHERE dept_code = ?;", (dept_code,)
    )
    if row is None:
        raise ValueError(f"Unknown department code: {dept_code}")
    return row[0]


def find_department_codes_by_keyword(keyword: str) -> List[str]:
    """Return department codes whose *name* contains the given keyword (case-insensitive)."""
    pat = f"%{keyword.lower()}%"
    rows = _fetchall(
        "SELECT dept_code FROM departments WHERE LOWER(dept_name) LIKE ? ORDER BY dept_code ASC;",
        (pat,),
    )
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Expense categories
# ---------------------------------------------------------------------------

def list_expense_categories() -> List[str]:
    """Return a list of *category codes* (e.g. ["RESEARCH", "CAPEX", ...])."""
    rows = _fetchall("SELECT cat_code FROM expense_categories ORDER BY cat_code ASC;")
    return [r[0] for r in rows]


def get_category_name(cat_code: str) -> str:
    """Return the human-readable name given a category *code*."""
    row = _fetchone(
        "SELECT cat_name FROM expense_categories WHERE cat_code = ?;", (cat_code,)
    )
    if row is None:
        raise ValueError(f"Unknown category code: {cat_code}")
    return row[0]


def find_category_codes_by_keyword(keyword: str) -> List[str]:
    """Return category codes whose *name* contains the keyword (case-insensitive)."""
    pat = f"%{keyword.lower()}%"
    rows = _fetchall(
        "SELECT cat_code FROM expense_categories WHERE LOWER(cat_name) LIKE ? ORDER BY cat_code ASC;",
        (pat,),
    )
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Expenses retrieval
# ---------------------------------------------------------------------------

def get_expense_amount(year: int, dept_code: str, cat_code: str) -> float:
    """Return the *amount in millions* for a (year, department code, category code) triple.

    Parameters
    ----------
    year       : int   – fiscal year (e.g. 2015)
    dept_code  : str   – department code such as "RD"
    cat_code   : str   – category code such as "RESEARCH"
    """
    row = _fetchone(
        """
        SELECT e.amount_million
        FROM   expenses e
        JOIN   departments d ON d.dept_id = e.dept_id AND d.dept_code = ?
        JOIN   expense_categories c ON c.cat_id = e.cat_id AND c.cat_code = ?
        WHERE  e.year = ?;
        """,
        (dept_code, cat_code, year),
    )
    if row is None:
        raise ValueError(
            f"No expense found for (year={year}, dept={dept_code}, cat={cat_code})."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# Generic math / formatting helpers (stateless)
# ---------------------------------------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the % change from *old_value* ➜ *new_value* (negative means decrease)."""
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a float as a percentage string with a fixed number of decimals."""
    rounded = round(value, decimals)
    return f"{rounded:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (not required for the correct path)
# ---------------------------------------------------------------------------

def get_total_expense_for_year(year: int) -> float:
    """Return the *total* company expense (all departments & categories) for a year.
    This is **not** needed for answering the main question but may appear tempting.
    """
    row = _fetchone("SELECT SUM(amount_million) FROM expenses WHERE year = ?;", (year,))
    return float(row[0]) if row and row[0] is not None else 0.0


def get_average_expense_by_category(year: int, cat_code: str) -> float:
    """Average expense across departments for a given category & year (distraction)."""
    row = _fetchone(
        """
        SELECT AVG(e.amount_million)
        FROM   expenses e
        JOIN   expense_categories c ON c.cat_id = e.cat_id AND c.cat_code = ?
        WHERE  e.year = ?;
        """,
        (cat_code, year),
    )
    return float(row[0]) if row and row[0] is not None else 0.0
