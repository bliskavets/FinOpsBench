import sqlite3
from typing import List, Tuple, Dict

"""
Tools (Augmented)
=================
A richer set of abstractions on top of the *augmented* synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.
All functions exposed here are intended to be "tools" that a language-model
agent can invoke.  No raw SQL strings should be required from the agent – it
interacts only through the high-level functions provided below.

Design goals:
1. Preserve the ability to recover the correct answer (R&D expense growth
   2012→2013) through **multiple hops**.
2. Provide extra, potentially distracting, affordances so that the
   environment is non-trivial for an agentic reasoner.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _connect(db_path: str = DEFAULT_DB_PATH):
    """Return a read-only SQLite connection."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# TOOL 1 – discover departments
# ---------------------------------------------------------------------------

def list_departments(db_path: str = DEFAULT_DB_PATH) -> List[str]:
    """Return a sorted list of all department names available in the DB."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM departments ORDER BY name;")
        rows = cur.fetchall()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# TOOL 2 – map department name → id
# ---------------------------------------------------------------------------

def get_department_id(name: str, db_path: str = DEFAULT_DB_PATH) -> int:
    """Return the primary-key ID for the given department name."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM departments WHERE name = ?;", (name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Department '{name}' not found.")
    return int(row[0])

# ---------------------------------------------------------------------------
# TOOL 3 – discover expense categories
# ---------------------------------------------------------------------------

def list_expense_categories(db_path: str = DEFAULT_DB_PATH) -> List[str]:
    """Return all available expense category labels (e.g. 'Total', 'Travel')."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT category FROM expense_categories ORDER BY category;")
        rows = cur.fetchall()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# TOOL 4 – map category → id
# ---------------------------------------------------------------------------

def get_category_id(category: str, db_path: str = DEFAULT_DB_PATH) -> int:
    """Return the ID associated with a human-readable expense category label."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM expense_categories WHERE category = ?;", (category,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Expense category '{category}' not found.")
    return int(row[0])

# ---------------------------------------------------------------------------
# TOOL 5 – list fiscal years with any data for a department/category
# ---------------------------------------------------------------------------

def list_years_with_expense(department_id: int, category_id: int, db_path: str = DEFAULT_DB_PATH) -> List[int]:
    """
    Return a sorted list of fiscal years for which we have at least one entry
    in `dept_quarterly_expenses` for the given department *and* category.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT year
              FROM dept_quarterly_expenses
             WHERE department_id = ? AND category_id = ?
             ORDER BY year;
            """,
            (department_id, category_id),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# TOOL 6 – get **quarterly** expense value
# ---------------------------------------------------------------------------

def fetch_quarterly_expense(year: int, quarter: int, department_id: int, category_id: int,
                            db_path: str = DEFAULT_DB_PATH) -> float:
    """Return the expense amount (in millions USD) for a single quarter."""
    if quarter not in (1, 2, 3, 4):
        raise ValueError("Quarter must be an integer between 1 and 4.")
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_million
              FROM dept_quarterly_expenses
             WHERE year=? AND quarter=? AND department_id=? AND category_id=?;
            """,
            (year, quarter, department_id, category_id),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No data for year={year}, Q{quarter}, dept_id={department_id}, cat_id={category_id}."
        )
    return float(row[0])

# ---------------------------------------------------------------------------
# TOOL 7 – convenience: aggregate **yearly** expense for a dept/category
# ---------------------------------------------------------------------------

def sum_expense_for_year(year: int, department_id: int, category_id: int,
                         db_path: str = DEFAULT_DB_PATH) -> float:
    """
    Sum the four quarterly expense values for a given year / department /
    category and return the total (in millions USD).
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount_million)
              FROM dept_quarterly_expenses
             WHERE year=? AND department_id=? AND category_id=?;
            """,
            (year, department_id, category_id),
        )
        row = cur.fetchone()
    if row is None or row[0] is None:
        raise ValueError("No expense data found for provided filters.")
    return float(row[0])

# ---------------------------------------------------------------------------
# TOOL 8 – compute percentage change
# ---------------------------------------------------------------------------

def compute_percentage_change(old_value: float, new_value: float) -> str:
    """
    Compute percentage change (new - old) / old * 100 and return a formatted
    string with one decimal place and a percent sign.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")
    pct = (new_value - old_value) / old_value * 100.0
    pct = round(pct, 1)
    return f"{pct}%"

# ---------------------------------------------------------------------------
# Additional *decoy* tools (they are useful in isolation but not required for
# the final answer – included to increase the search space)
# ---------------------------------------------------------------------------

def list_quarters() -> List[int]:
    """Return [1, 2, 3, 4]."""
    return [1, 2, 3, 4]


def fetch_department_total_all_years(department_name: str, db_path: str = DEFAULT_DB_PATH) -> Dict[int, float]:
    """
    Return a dictionary {year: total_expense} for *all* years for the given
    department (category='Total'). Mostly a convenience but could be used to
    shortcut multi-hop reasoning.
    """
    dept_id = get_department_id(department_name, db_path)
    cat_id = get_category_id("Total", db_path)

    years = list_years_with_expense(dept_id, cat_id, db_path)
    result = {}
    for yr in years:
        result[yr] = sum_expense_for_year(yr, dept_id, cat_id, db_path)
    return result

# ---------------------------------------------------------------------------
# The list of callable tools is simply everything defined above EXCEPT the
# helper `_connect`.  Agents will receive these via reflection in agent.py.
# ---------------------------------------------------------------------------