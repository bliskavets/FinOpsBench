import os
import sqlite3
from typing import List, Tuple

"""A small toolkit that exposes narrow, finance-specific primitives on top of the
synthetic_finance.db database.  These helpers are the ONLY way an agent can touch
persistent data – direct SQL access is **not** allowed.  The tools are intentionally
kept low-level so that answering even seemingly simple questions will usually
require multiple calls (multi-hop reasoning).
"""

# Location of the sqlite file.  A caller may override through the standard
# environment variable if the DB lives elsewhere.
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _open_conn():
    """Return a read-only sqlite3 connection to the finance DB."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Could not locate synthetic database at {DB_PATH}. Did you forget to "
            "generate it first?"
        )
    # URI trick to open the DB in read-only mode – protects the data from
    # accidental writes by an agent.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def list_years_with_expense(plan_category: str, region: str) -> List[int]:
    """Return a sorted list of fiscal years for which we have an expense record.

    Args:
        plan_category: e.g. "defined benefit", "defined contribution".
        region:        e.g. "US", "Non-US".

    Example usage:
        years = list_years_with_expense("defined benefit", "Non-US")
        # -> [2008, 2009, 2010]
    """
    query = (
        "SELECT DISTINCT fiscal_year FROM retirement_plan_expenses "
        "WHERE plan_category = ? AND region = ? ORDER BY fiscal_year ASC"
    )
    with _open_conn() as conn:
        cur = conn.execute(query, (plan_category, region))
        rows = cur.fetchall()
    return [row[0] for row in rows]


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_expense(plan_category: str, region: str, fiscal_year: int) -> float:
    """Fetch the amount (in millions of USD) for a single expense record.

    The function raises a ValueError if the requested combination is not found.
    """
    query = (
        "SELECT amount_million FROM retirement_plan_expenses "
        "WHERE plan_category = ? AND region = ? AND fiscal_year = ?"
    )
    with _open_conn() as conn:
        cur = conn.execute(query, (plan_category, region, fiscal_year))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No expense found for {plan_category!r} / {region!r} in {fiscal_year}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 3
# ---------------------------------------------------------------------------

def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Return the percentage change from old_value to new_value, rounded to 1-dp.

    Standard finance formula: ((new - old) / old) * 100.  An error is raised for
    division by zero.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change because old value is 0.")
    pct = (new_value - old_value) / old_value * 100
    return round(pct, 1)


__all__: Tuple[str, ...] = (
    "list_years_with_expense",
    "get_expense",
    "calculate_percentage_change",
)