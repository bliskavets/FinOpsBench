import sqlite3
from typing import List, Union

# -----------------------------------------------------------------------------
# tools_augmented.py – A richer toolbox that sits on top of the *augmented*
# synthetic_finance.db produced by synthetic_db_generator_augmented.py.
# -----------------------------------------------------------------------------
# IMPORTANT:  All helpers below are **abstractions**.  The agent never deals
#             with raw SQL or table names – it only sees these documented
#             functions.
# -----------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"

# ------------------------------
# Internal helpers (private)
# ------------------------------

def _open_db():
    return sqlite3.connect(DB_PATH)


def _fetch_scalar(query: str, params: tuple) -> int:
    """Run a parameterised SELECT that is expected to return a single value."""
    conn = _open_db()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for the given parameters: " + str(params))
        return row[0]
    finally:
        conn.close()


# ------------------------------
# Public tools
# ------------------------------

def list_all_category_names() -> List[str]:
    """Return a list with **all** expenditure category names present in the DB."""
    conn = _open_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM expenditure_categories ORDER BY name;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_category_names_by_type(category_type: str) -> List[str]:
    """Return all category names whose *category_type* matches the argument."""
    conn = _open_db()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT name
            FROM   expenditure_categories
            WHERE  category_type = ?
            ORDER BY name;
            """,
            (category_type,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_category_type(category_name: str) -> str:
    """Return the *category_type* for a given category name (e.g. 'second_generation')."""
    return _fetch_scalar(
        """
        SELECT category_type
        FROM   expenditure_categories
        WHERE  name = ?;
        """,
        (category_name,),
    )


def get_yearly_expenditure(year: Union[int, str], category_name: str) -> int:
    """Generic accessor – fetch the numeric amount (in thousands USD) for a specific (year, category)."""
    yr = int(year)
    return _fetch_scalar(
        """
        SELECT ye.amount
        FROM   yearly_expenditures AS ye
               JOIN expenditure_categories AS ec ON ec.id = ye.category_id
        WHERE  ye.year = ? AND ec.name = ?;
        """,
        (yr, category_name),
    )


# -----------------------------------------------------------------------------
# Convenience wrappers (make an agent's life *appear* easy – decoys exist!)
# -----------------------------------------------------------------------------

def get_second_generation_leasing_costs(year: Union[int, str]) -> int:
    """Return the *second_generation_leasing_costs* amount for the given fiscal year."""
    return get_yearly_expenditure(year, "second_generation_leasing_costs")


def get_other_deferred_leasing_costs(year: Union[int, str]) -> int:
    """Return the *other_deferred_leasing_costs* amount for the given fiscal year."""
    return get_yearly_expenditure(year, "other_deferred_leasing_costs")


# -----------------------------------------------------------------------------
# Aggregation helpers – could be used but are **not** necessary for the answer.
# They serve mainly as distraction / alternative reasoning paths.
# -----------------------------------------------------------------------------

def sum_yearly_expenditures_by_type(year: Union[int, str], category_type: str) -> int:
    """Return the *sum* of all expenditures for a given (year, category_type) pair."""
    yr = int(year)
    conn = _open_db()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(ye.amount)
            FROM   yearly_expenditures AS ye
                   JOIN expenditure_categories AS ec ON ec.id = ye.category_id
            WHERE  ye.year = ? AND ec.category_type = ?;
            """,
            (yr, category_type),
        )
        result = cur.fetchone()[0]
        return int(result or 0)
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# Generic maths helper – identical to the simpler environment but re-exported
# so that the agent has access in the augmented setting.
# -----------------------------------------------------------------------------

def calculate_percentage(part: Union[int, float], whole: Union[int, float]) -> str:
    """Compute *part* as a % of *whole* – rounded to one decimal place and suffixed with '%'."""
    part_val = float(part)
    whole_val = float(whole)
    if whole_val == 0:
        raise ValueError("'whole' must be non-zero to compute a percentage.")
    pct = (part_val / whole_val) * 100.0
    return f"{pct:.1f}%"