import sqlite3
from typing import List, Sequence, Union

"""
Tools (augmented layer)
======================
These tools sit on top of the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.  They purposefully split the retrieval
and the arithmetic into multiple discrete steps so that an LLM agent must chain
several tool calls in order to arrive at the final answer.

NOTE -------------------------------------------------------------
The agent that will receive these tools is **NOT** allowed direct SQL access.
All SQL happens inside the helper functions below; only curated abstractions
are exposed through the public-facing tool functions.
------------------------------------------------------------------

High-level vocabulary
---------------------
• *non-cash expense*  – any expense category whose `is_non_cash = 1` in the
  `expense_categories` table (for this scenario, the only one is
  "depreciation").
"""

DB_PATH: str = "synthetic_finance.db"  # default filename

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools) ------------------------------------
# ---------------------------------------------------------------------------

def _with_conn(fn):
    """Decorator: open a read-only connection, hand it to wrapped function."""
    def wrapper(*args, **kwargs):
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            return fn(conn, *args, **kwargs)

    return wrapper


@_with_conn
def _get_year_id(conn: sqlite3.Connection, year: int) -> int:
    row = conn.execute("SELECT id FROM years WHERE fiscal_year = ?;", (year,)).fetchone()
    if row is None:
        raise ValueError(f"No data for fiscal year {year}.")
    return int(row["id"])


@_with_conn
def _get_category_id(conn: sqlite3.Connection, name: str) -> int:
    row = conn.execute("SELECT id FROM expense_categories WHERE name = ?;", (name.lower(),)).fetchone()
    if row is None:
        raise ValueError(f"Unknown expense category '{name}'.")
    return int(row["id"])


@_with_conn
def _get_category_name_by_id(conn: sqlite3.Connection, cat_id: int) -> str:
    row = conn.execute("SELECT name FROM expense_categories WHERE id = ?;", (cat_id,)).fetchone()
    if row is None:
        raise ValueError("Invalid category id.")
    return str(row["name"])


# ---------------------------------------------------------------------------
# Public tool functions ------------------------------------------------------
# ---------------------------------------------------------------------------

def list_non_cash_categories() -> List[str]:
    """Return a list of *names* for all categories flagged as non-cash.

    Example
    -------
    >>> list_non_cash_categories()
    ['depreciation']
    """

    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT name FROM expense_categories WHERE is_non_cash = 1 ORDER BY name;"
        ).fetchall()
        return [r[0] for r in rows]


def list_all_categories() -> List[str]:
    """Return names of *all* defined expense categories (sorted). Useful but noisy."""
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute("SELECT name FROM expense_categories ORDER BY name;").fetchall()
        return [r[0] for r in rows]


def get_expense_amount(category: str, year: int) -> float:
    """Fetch the amount (in millions) for *category* in the specified fiscal year.

    Parameters
    ----------
    category : str
        Name of the category, case-insensitive (e.g., "depreciation", "fuel").
    year : int
        Fiscal year.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cat_id_row = conn.execute(
            "SELECT id FROM expense_categories WHERE lower(name) = lower(?);", (category,)
        ).fetchone()
        if cat_id_row is None:
            raise ValueError(f"Unknown category '{category}'.")
        cat_id = cat_id_row[0]
        year_id = _get_year_id(year)
        row = conn.execute(
            """
            SELECT amount_millions FROM expenses
            WHERE year_id = ? AND category_id = ?;
            """,
            (year_id, cat_id),
        ).fetchone()
        if row is None:
            raise ValueError(f"No expense data for category '{category}' in year {year}.")
        return float(row[0])


def get_total_operating_expense(year: int) -> float:
    """Return the TOTAL operating expense (in millions) for the given year."""
    year_id = _get_year_id(year)
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT total_amount_millions FROM total_operating_expenses WHERE year_id = ?;",
            (year_id,),
        ).fetchone()
        if row is None:
            raise ValueError(f"Total operating expense not recorded for year {year}.")
        return float(row[0])


def sum_expenses_for_categories(categories: Sequence[str], year: int) -> float:
    """Sum the expense amounts (in millions) of multiple *categories* for the year.

    This is a convenience wrapper that saves an agent from looping manually.
    The agent must still: (1) know/decide which categories to include, and then
    (2) call this function or `get_expense_amount` individually followed by its
    own summation logic.
    """
    total = 0.0
    for cat in categories:
        total += get_expense_amount(cat, year)
    return total


def compute_percentage(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """Return *numerator / denominator* expressed as a percentage (e.g., 12.5)."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    return (float(numerator) / float(denominator)) * 100.0


# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not needed for the shortest path) --------
# ---------------------------------------------------------------------------

def get_interest_expense(year: int) -> float:
    """Fetch the *interest* expense for the given year (irrelevant to OPEX question)."""
    return get_expense_amount("interest", year)


def describe_category(category: str) -> str:
    """Return a textual description of whether the category is cash or non-cash.

    Useful for agents that want clarification but not required for the core
    computation.
    """
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT is_non_cash FROM expense_categories WHERE lower(name)=lower(?);", (category,)
        ).fetchone()
        if row is None:
            raise ValueError(f"Unknown category '{category}'.")
        flag = int(row[0])
    return f"{category.lower()} is {'non-cash' if flag == 1 else 'cash'} expense."