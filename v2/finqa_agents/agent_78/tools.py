import sqlite3
from pathlib import Path
from typing import List, Union

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

############################
# Low-level DB interaction #
############################

def _query_db(query: str, params: Union[tuple, list] = ()) -> List[tuple]:
    """Helper that performs a read-only SQL query and returns all fetched rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

######################
# Public agent tools #
######################


def list_addition_years() -> List[int]:
    """
    Return a list with all fiscal years that have a registered *additions* figure
    in the financial database. The years are returned as integers, e.g. 2007.
    """
    rows = _query_db("SELECT year FROM additions ORDER BY year")
    return [r[0] for r in rows]


def get_additions_amount_by_year(year: int) -> int:
    """
    Given a fiscal *year*, return the amount (in USD, whole number) reported as
    *additions during the period* for that year. If the year is not present in
    the database, the tool raises a ValueError.
    """
    rows = _query_db("SELECT amount FROM additions WHERE year = ?", (year,))
    if not rows:
        raise ValueError(f"No additions data for year {year}.")
    return rows[0][0]


def compute_average(values: List[int]) -> float:
    """
    Utility tool that receives a list of numeric values and returns their
    arithmetic mean as a *float*. It does **not** round the result.
    """
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(values) / len(values)

# --- Additional (distractor) tools ---------------------------------------

def get_deductions_amount_by_year(year: int) -> int:
    """
    Return the amount of *deductions* for a given year. This dataset stores no
    such values, therefore the function always raises ValueError.
    It exists only as a potentially misleading option for the agent.
    """
    raise ValueError("Deductions data not available in the current database.")

__all__ = [
    "list_addition_years",
    "get_additions_amount_by_year",
    "compute_average",
    "get_deductions_amount_by_year",
]