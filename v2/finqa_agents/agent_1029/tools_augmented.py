import sqlite3
from typing import List, Dict

# ---------------------------------------------------------------------------
# AUGMENTED TOOLING LAYER
# ---------------------------------------------------------------------------
# The tools below sit on top of the *augmented* synthetic_finance.db created
# by synthetic_db_generator_augmented.py.  They intentionally expose data in
# smaller chunks so that answering the target question (percent change in
# rent expense 2012 → 2013) requires multiple tool invocations.
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"

###############################################################################
# Low-level helpers (internal use only – not exported as tools)
###############################################################################

def _run_query(sql: str, params: tuple = ()):  # noqa: D401
    """Run *sql* with *params* and return ``cursor.fetchall()`` list."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Tools that expose the EXPENSE subsystem ------------------------------------
###############################################################################

def list_expense_categories() -> List[str]:
    """Return a list of all expense category names (sorted alphabetically)."""
    rows = _run_query("SELECT name FROM expense_categories ORDER BY name;")
    return [r[0] for r in rows]


def get_expense_category_id(category_name: str) -> int:
    """Return the numeric *id* for a given *category_name*.

    Raises
    ------
    ValueError
        If the category name does not exist.
    """
    rows = _run_query(
        "SELECT id FROM expense_categories WHERE name = ?;", (category_name,)
    )
    if not rows:
        raise ValueError(f"Unknown expense category: {category_name}")
    return int(rows[0][0])


def list_years_with_expense(category_id: int) -> List[int]:
    """Return all fiscal years for which we have data for *category_id*."""
    rows = _run_query(
        "SELECT year FROM expense_records WHERE category_id = ? ORDER BY year;",
        (category_id,),
    )
    return [int(r[0]) for r in rows]


def get_expense_amount(category_id: int, year: int) -> float:
    """Return the expense amount (in millions USD) for *category_id* in *year*."""
    rows = _run_query(
        """
        SELECT amount_million
        FROM   expense_records
        WHERE  category_id = ? AND year = ?;
        """,
        (category_id, year),
    )
    if not rows:
        raise ValueError(
            f"No expense figure found for category_id={category_id} and year={year}."
        )
    return float(rows[0][0])


def get_expenses_for_year(year: int) -> Dict[str, float]:
    """Return a mapping {category_name: amount_million} for the supplied *year*."""
    rows = _run_query(
        """
        SELECT c.name, r.amount_million
        FROM   expense_records r
        JOIN   expense_categories c ON c.id = r.category_id
        WHERE  r.year = ?;
        """,
        (year,),
    )
    return {name: float(amount) for name, amount in rows}

###############################################################################
# Generic numeric helpers ----------------------------------------------------
###############################################################################

def calculate_percent_increase(old_value: float, new_value: float) -> float:
    """Return raw percent increase from *old_value* to *new_value*."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero base value.")
    return (new_value - old_value) / old_value * 100.0

###############################################################################
# Distractor tools – provide data not needed for the correct answer ----------
###############################################################################

def get_total_lease_commitment(year: int) -> float:
    """Return *total* lease commitment (in millions USD) for a given *year*."""
    rows = _run_query(
        "SELECT total_million FROM lease_commitments WHERE year = ?;", (year,)
    )
    if not rows:
        raise ValueError(f"No lease commitment data for year {year}.")
    return float(rows[0][0])


def get_performance_share_fair_value(grant_year: int) -> float:
    """Return the grant-date Monte Carlo fair value of performance shares."""
    rows = _run_query(
        "SELECT fair_value_usd FROM performance_share_valuations WHERE grant_year = ?;",
        (grant_year,),
    )
    if not rows:
        raise ValueError(f"No performance share data for year {grant_year}.")
    return float(rows[0][0])

###############################################################################
# __all__ so that * import in agent code cleanly exposes only tool functions
###############################################################################

__all__ = [
    # Expense subsystem
    "list_expense_categories",
    "get_expense_category_id",
    "list_years_with_expense",
    "get_expense_amount",
    "get_expenses_for_year",
    # Math helper
    "calculate_percent_increase",
    # Distractors
    "get_total_lease_commitment",
    "get_performance_share_fair_value",
]
