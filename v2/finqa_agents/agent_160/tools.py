import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH = Path("synthetic_finance.db")

#############################
# Low-level helper
#############################

def _connect():
    """Return a connection to the SQLite synthetic finance DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' was not found. Make sure to run the synthetic_db_generator first."
        )
    return sqlite3.connect(DB_PATH)

#############################
# Tools exposed to the agent
#############################

def fetch_net_revenue(year: int) -> float:
    """
    Retrieve the company net revenue (in millions of dollars) for a given year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g. 2006).

    Returns
    -------
    float
        Net revenue for that year in millions.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM net_revenue_yearly WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No net revenue data for year {year}.")
        return row[0]

def fetch_variance_amount(description: str) -> float:
    """
    Get the amount (in millions of dollars) associated with a revenue variance component.

    For example, passing description="fuel recovery" returns 42.6.
    Matching is case-insensitive.
    """
    desc_lower = description.lower()
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM variance_components WHERE lower(description)=?;",
            (desc_lower,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Variance component '{description}' not found in the database."
            )
        return row[0]

def compute_difference(value_later: float, value_earlier: float) -> float:
    """
    Compute the absolute change between two values (later minus earlier).
    """
    return value_later - value_earlier

def compute_percentage(part: float, whole: float) -> float:
    """
    Compute what percentage `part` is of `whole`.
    Raises ZeroDivisionError if `whole` is zero.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage: divisor is zero.")
    return (part / whole) * 100.0

def list_all_variance_components() -> List[Tuple[str, float]]:
    """
    Return a list of all (description, amount) tuples for variance components.
    Useful for exploration; not strictly necessary to solve the task.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT description, amount FROM variance_components;")
        return cur.fetchall()