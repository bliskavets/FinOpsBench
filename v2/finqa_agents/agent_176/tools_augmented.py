import sqlite3
from pathlib import Path
from typing import List, Dict

"""
Augmented Toolset for querying the *augmented* synthetic_finance.db
------------------------------------------------------------------
The database schema (see synthetic_db_generator_augmented.py) is now:

    expense_categories(id INTEGER PRIMARY KEY, name TEXT UNIQUE)
    expense_quarterly(category_id INTEGER, year INTEGER, quarter INTEGER, amount_mn REAL)

All numbers are stored in *millions* of dollars.

The helper layer below purposefully exposes fairly low-level primitives so that
an LLM agent must chain several calls (multiple hops) to ultimately answer the
question.  A few convenience wrappers are still provided so that a *human*
reference solution can remain readable in `correct_plan_augmented.py`.
"""

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _connect():
    return sqlite3.connect(_DB_PATH)


def _get_category_id(category_name: str) -> int:
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM expense_categories WHERE name = ?", (category_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown category: {category_name}")
        return row[0]


# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are the functions the agent will be able to call
# ---------------------------------------------------------------------------

def list_all_categories() -> List[str]:
    """Return every distinct expense category present in the DB."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM expense_categories ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def list_years_for_category(category: str) -> List[int]:
    """List all years for which quarterly data exists for `category`."""
    cat_id = _get_category_id(category)
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT DISTINCT year FROM expense_quarterly WHERE category_id = ? ORDER BY year",
            (cat_id,),
        )
        return [row[0] for row in cur.fetchall()]


def get_quarterly_expense(category: str, year: int, quarter: int) -> float:
    """Return the expense amount for a single quarter."""
    if not 1 <= quarter <= 4:
        raise ValueError("quarter must be between 1 and 4 (inclusive)")
    cat_id = _get_category_id(category)
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_mn
            FROM expense_quarterly
            WHERE category_id = ? AND year = ? AND quarter = ?
            """,
            (cat_id, year, quarter),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No data for category={category}, year={year}, quarter={quarter}"
            )
        return row[0]


def get_all_quarterly_expenses(category: str, year: int) -> Dict[int, float]:
    """Return a mapping {quarter -> amount} for all four quarters of a given year."""
    cat_id = _get_category_id(category)
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT quarter, amount_mn
            FROM expense_quarterly
            WHERE category_id = ? AND year = ?
            ORDER BY quarter
            """,
            (cat_id, year),
        )
        rows = cur.fetchall()
    if len(rows) != 4:
        raise ValueError(f"Expected 4 quarters, found {len(rows)} rows for {category} {year}")
    return {q: amt for q, amt in rows}


def get_yearly_expense(category: str, year: int) -> float:
    """Return the *total* expense for a category in a given year (sum of four quarters)."""
    quarterly = get_all_quarterly_expenses(category, year)
    return round(sum(quarterly.values()), 2)


def compute_difference(new_value: float, old_value: float) -> float:
    """Simple arithmetic helper to emphasise multi-step reasoning."""
    return new_value - old_value


def calculate_percentage(part: float, whole: float) -> float:
    """Return what percentage `part` is of `whole` (as a float, e.g. 8.6)."""
    if whole == 0:
        raise ValueError("Cannot compute percentage with a zero denominator")
    return (part / whole) * 100

# ---------------------------------------------------------------------------
# Distractor tools (increase surface area for the agent)
# ---------------------------------------------------------------------------

def get_average_quarterly_expense(category: str, year: int) -> float:
    """Return the *average* expense per quarter – not directly useful for the target question."""
    quarterly = get_all_quarterly_expenses(category, year)
    return round(sum(quarterly.values()) / 4, 2)


def list_categories_above_threshold(year: int, threshold: float) -> List[str]:
    """Return categories where the *yearly* expense exceeds `threshold` (in millions)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.name, SUM(q.amount_mn) AS yearly_total
            FROM expense_quarterly q
            JOIN expense_categories c ON c.id = q.category_id
            WHERE q.year = ?
            GROUP BY c.name
            HAVING yearly_total > ?
            ORDER BY yearly_total DESC
            """,
            (year, threshold),
        )
        return [row[0] for row in cur.fetchall()]