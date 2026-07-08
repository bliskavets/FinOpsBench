import sqlite3
from functools import lru_cache
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # the augmented DB is always created at this path by the harness

# ---------------------------------------------------------------------------
# Internal helper – never exposed to the language-model directly
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: Tuple = ()):
    """Execute a read-only SQL query against the finance DB and return all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public Tools (augmented set)
# ---------------------------------------------------------------------------
# NOTE: Each function is intentionally granular so that answering the question
#       requires *multiple* tool calls (IDs ↔ names, year look-ups, etc.).
# ---------------------------------------------------------------------------

@lru_cache(None)
def list_all_years() -> List[int]:
    """Return every fiscal year for which *any* expense data exists, unsorted."""
    rows = _run_query("SELECT year FROM dim_year;")
    return [r[0] for r in rows]


def find_latest_year(years: List[int]) -> int:
    """Given a list of years, return the maximum (latest) one."""
    if not years:
        raise ValueError("Empty year list supplied to find_latest_year()")
    return max(years)


@lru_cache(None)
def get_year_id(year: int) -> int:
    """Translate a fiscal year (e.g., 2015) into its surrogate key in dim_year."""
    rows = _run_query("SELECT id FROM dim_year WHERE year = ? LIMIT 1;", (year,))
    if not rows:
        raise ValueError(f"Year {year} not present in the database")
    return rows[0][0]


@lru_cache(None)
def get_category_id(category_name: str) -> int:
    """Translate a category name (case-insensitive) into its surrogate key."""
    rows = _run_query(
        """
        SELECT id FROM dim_category
        WHERE lower(name) = lower(?) LIMIT 1;
        """,
        (category_name,),
    )
    if not rows:
        raise ValueError(f"Category '{category_name}' not found")
    return rows[0][0]


def has_expense(year: int, category_name: str) -> bool:
    """Return TRUE if an amount exists for the given year & category (else FALSE)."""
    y_id = get_year_id(year)
    c_id = get_category_id(category_name)
    rows = _run_query(
        """
        SELECT 1 FROM fact_expense
        WHERE year_id = ? AND category_id = ? LIMIT 1;
        """,
        (y_id, c_id),
    )
    return bool(rows)


def get_expense_amount_by_ids(year_id: int, category_id: int) -> float:
    """Return the expense amount (in millions USD) for a year_id & category_id."""
    rows = _run_query(
        """
        SELECT amount_mil FROM fact_expense
        WHERE year_id = ? AND category_id = ? LIMIT 1;
        """,
        (year_id, category_id),
    )
    if not rows:
        raise ValueError("Expense not found for supplied year_id / category_id")
    return rows[0][0]


def calculate_percentage(part: float, whole: float) -> str:
    """Return `part` as a percent of `whole`, rounded to one decimal, with % sign."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage – denominator is zero")
    return f"{(part / whole) * 100:.1f}%"

# ------------- Distractor / informational tools (not required but available) -------------

def get_group_categories(group_name: str) -> List[str]:
    """Return all category names that belong to the supplied group_name (e.g. 'noninterest')."""
    rows = _run_query(
        "SELECT name FROM dim_category WHERE lower(group_name) = lower(?);",
        (group_name,),
    )
    return [r[0] for r in rows]


def get_marketing_expense(year: int) -> float:
    """Return the marketing expense for a given year (may mislead an incautious agent)."""
    y_id = get_year_id(year)
    cat_id = get_category_id("marketing expense")
    return get_expense_amount_by_ids(y_id, cat_id)

# ---------------------------------------------------------------------------
# Expose the tools to the agentic framework
# ---------------------------------------------------------------------------
__all__ = [
    "list_all_years",
    "find_latest_year",
    "get_year_id",
    "get_category_id",
    "has_expense",
    "get_expense_amount_by_ids",
    "calculate_percentage",
    # Distractors
    "get_group_categories",
    "get_marketing_expense",
]