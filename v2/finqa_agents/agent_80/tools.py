import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper that opens the database connection each time (stateless simple API)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: tuple = ()):
    """Internal helper to run a read-only query on the sqlite database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools the agent can invoke
# ---------------------------------------------------------------------------

def list_retirement_plans() -> List[str]:
    """
    Return a list of all retirement/savings plans for which obligation data is
    stored in the system. The names can be used with the other tools.
    """
    rows = _query_db("SELECT DISTINCT plan_name FROM obligations ORDER BY plan_name")
    return [r[0] for r in rows]


def get_available_years(plan_name: str) -> List[int]:
    """
    Given a plan name, return an ordered list (ascending) of years for which
    an obligation amount is recorded.
    """
    rows = _query_db(
        "SELECT year FROM obligations WHERE plan_name = ? ORDER BY year ASC",
        (plan_name.lower(),),
    )
    return [int(r[0]) for r in rows]


def get_obligation_amount(plan_name: str, year: int) -> float:
    """
    Retrieve the obligation amount (in millions of dollars) recorded for a
    given plan in a specific year. Raises ValueError if no record exists.
    """
    rows = _query_db(
        "SELECT amount_millions FROM obligations WHERE plan_name = ? AND year = ?",
        (plan_name.lower(), year),
    )
    if not rows:
        raise ValueError(f"No obligation record found for plan '{plan_name}' in {year}.")
    return float(rows[0][0])


def compute_percentage_change(new_value: float, old_value: float, precision: int = 1) -> str:
    """
    Compute the percentage increase (or decrease) from old_value to new_value.
    The result is returned as a string with the specified number of decimal
    places followed by the '%' sign.

    Example: compute_percentage_change(22.7, 21.6) -> '5.1%'
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of zero.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{pct:.{precision}f}%"