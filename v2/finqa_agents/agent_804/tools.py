import sqlite3
from typing import List

"""
Tools for accessing joint-venture debt data that lives in the
`synthetic_finance.db` SQLite database.
Each tool is deliberately narrow so that answering the question requires the
agent to perform several steps / tool invocations.

All functions are pure, side-effect-free helpers that establish their own
read-only connection to the database, fetch the requested information and then
close the connection again.
"""

DATABASE_PATH = "synthetic_finance.db"


def _query_single_amount(year_label: str) -> int:
    """Internal helper – returns the amount for the given `year_label`."""
    conn = sqlite3.connect(DATABASE_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount FROM joint_venture_debt WHERE year_label = ?;",
        (year_label,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No joint-venture debt entry found for label: {year_label}")
    return int(row[0])


# ---------------------------------------------------------------------------
# PUBLIC TOOLS (these will be visible to the agent)
# ---------------------------------------------------------------------------

def fetch_joint_venture_debt(year_label: str) -> int:
    """Return the joint-venture debt amount (integer, dollars) for a given year
    label. Valid labels include "2012", "2013", …, "2016", "thereafter", and
    "total".
    """
    return _query_single_amount(year_label)


def list_years_2012_to_2016() -> List[str]:
    """Return an ordered list of the fiscal-year labels from 2012 through 2016
    inclusive. This is useful for agents that need to loop over those years
    without hard-coding them.
    """
    return ["2012", "2013", "2014", "2015", "2016"]


def get_label_after_2016() -> str:
    """Return the database label that represents the period *after* 2016 for joint
   -venture debt calculations. (Currently the label is the string
    "thereafter".)
    """
    return "thereafter"


def sum_numbers(numbers: List[int]) -> int:
    """Return the arithmetic sum of the provided list of integers."""
    return sum(numbers)


def subtract(minuend: int, subtrahend: int) -> int:
    """Return the result of `minuend − subtrahend`. Useful for computing
    differences between two already-calculated quantities."""
    return minuend - subtrahend