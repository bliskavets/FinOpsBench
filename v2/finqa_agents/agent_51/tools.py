import sqlite3
from typing import List, Union

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
# NOTE: every tool relies on the synthetic database generated in step-2.  The
# default filename is hard-coded here; the calling code (agents, evaluation
# scripts, etc.) are expected to ensure that this file exists in the working
# directory before invoking any tool.
DB_FILENAME = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# -----------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple = ()) -> Union[float, int]:
    """Execute *query* against the SQLite DB and return the first column of the
    first row.  The helper purposefully keeps the surface small so that the
    logic is easy to audit.
    """
    with sqlite3.connect(DB_FILENAME) as conn:
        cursor = conn.execute(query, params)
        row = cursor.fetchone()
        if row is None:
            raise ValueError("Query returned no rows. SQL: %s Params: %s" % (query, params))
        return row[0]


# -----------------------------------------------------------------------------
# Public tools
# -----------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """
    Return the list of fiscal years for which rent-expense data exists.

    Example usage (pseudo-code):
        years = list_available_years()  # → [2009, 2010, 2011]
    """
    with sqlite3.connect(DB_FILENAME) as conn:
        cursor = conn.execute("SELECT year FROM rent_expenses ORDER BY year ASC;")
        return [row[0] for row in cursor.fetchall()]


def get_rent_expense(year: int) -> float:
    """
    Fetch the rent expense (in millions of USD) for the specified *year*.

    Args:
        year: Four-digit fiscal year (e.g., 2011).

    Returns:
        A float representing the rent expense expressed in millions of USD.
    """
    value = _fetch_single_value(
        "SELECT amount_millions FROM rent_expenses WHERE year = ?;", (year,)
    )
    return float(value)


def compute_percentage_change(old_amount: float, new_amount: float) -> float:
    """
    Compute the percentage change from *old_amount* to *new_amount*.

    Example:
        compute_percentage_change(21.3, 26.7)  # → 25.3521…
    """
    if old_amount == 0:
        raise ValueError("old_amount cannot be zero when computing percentage change.")
    return (new_amount - old_amount) / old_amount * 100.0


def format_as_percentage(value: float, decimals: int = 1) -> str:
    """
    Format *value* as a percentage string with *decimals* decimal places.

    Example:
        format_as_percentage(25.352112)  # → '25.4%'
    """
    return f"{round(value, decimals):.{decimals}f}%"