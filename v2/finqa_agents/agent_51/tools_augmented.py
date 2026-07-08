import sqlite3
from typing import List, Dict, Union

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
DB_FILENAME = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Internal helpers (NOT exported as public tools)
# -----------------------------------------------------------------------------

def _fetchone(query: str, params: tuple = ()) -> Union[int, float, str]:
    """Run *query* and return the first column of the first row."""
    with sqlite3.connect(DB_FILENAME) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Query returned no rows. SQL={query} Params={params}")
        return row[0]


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    with sqlite3.connect(DB_FILENAME) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


# -----------------------------------------------------------------------------
# Public tools (exposed to the agent)
# -----------------------------------------------------------------------------

def list_expense_categories(only_operating: bool = False) -> List[str]:
    """Return a list of category names available in the DB.

    Args:
        only_operating: If True, return only categories flagged as operating
                         (is_operating = 1); otherwise return all categories.
    """
    if only_operating:
        rows = _fetchall(
            "SELECT name FROM expense_categories WHERE is_operating = 1 ORDER BY name ASC;"
        )
    else:
        rows = _fetchall("SELECT name FROM expense_categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Translate a human–readable *category_name* (e.g. 'rent') into its
    internal identifier from the *expense_categories* table."""
    return int(
        _fetchone(
            "SELECT id FROM expense_categories WHERE LOWER(name) = LOWER(?);",
            (category_name,),
        )
    )


def get_available_years_for_category(category_id: int) -> List[int]:
    """Return the list of fiscal years for which *yearly_expenses* rows exist for
    the specified *category_id*."""
    rows = _fetchall(
        "SELECT DISTINCT year FROM yearly_expenses WHERE category_id = ? ORDER BY year ASC;",
        (category_id,),
    )
    return [r[0] for r in rows]


def get_yearly_expense(category_id: int, year: int) -> float:
    """Return the *amount_millions* for the given (*category_id*, *year*)."""
    return float(
        _fetchone(
            """
            SELECT amount_millions FROM yearly_expenses
            WHERE category_id = ? AND year = ?;
            """,
            (category_id, year),
        )
    )


def compute_percentage_change(old_amount: float, new_amount: float) -> float:
    """Compute the % change from *old_amount* → *new_amount*."""
    if old_amount == 0:
        raise ValueError("old_amount cannot be zero when computing percentage change.")
    return (new_amount - old_amount) / old_amount * 100.0


def format_as_percentage(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string with *decimals* decimal places."""
    return f"{round(value, decimals):.{decimals}f}%"

# -----------------------------------------------------------------------------
# Supplementary / distractor tools (not required for the optimal plan)
# -----------------------------------------------------------------------------

def get_quarterly_expense(category_name: str, year: int, quarter: int) -> float:
    """Return the quarterly expense (in millions) for *category_name*.
    Intended mainly as a distraction – the yearly numbers already contain the
    information needed to answer the main question.
    """
    if quarter not in {1, 2, 3, 4}:
        raise ValueError("quarter must be 1, 2, 3 or 4.")
    cid = get_category_id(category_name)
    return float(
        _fetchone(
            """
            SELECT amount_millions FROM quarterly_expenses
            WHERE category_id = ? AND year = ? AND quarter = ?;
            """,
            (cid, year, quarter),
        )
    )


def get_total_lease_payment(year: int) -> int:
    """Return the scheduled lease payment (in thousands) for *year*.  This table
    looks related to the disclosure but is actually irrelevant for computing
    the rent-expense growth rate, thereby serving as a potential decoy.
    """
    return int(
        _fetchone(
            "SELECT amount_thousands FROM lease_payments_schedule WHERE year = ?;",
            (year,),
        )
    )