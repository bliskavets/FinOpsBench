import sqlite3
from functools import lru_cache
from typing import List

DB_PATH = "synthetic_finance.db"


@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached connection to the local synthetic SQLite database."""
    return sqlite3.connect(DB_PATH)


def get_matching_contribution(year: int) -> int:  # type: ignore
    """
    Return the dollar amount of the company's 401(k) matching contribution for
    a given calendar year.

    Parameters
    ----------
    year : int
        The four-digit calendar year of interest (e.g., 2016).

    Returns
    -------
    int
        Whole-dollar amount contributed as the company match for the specified
        year.
    """
    cur = _get_connection().cursor()
    cur.execute(
        "SELECT amount FROM matching_contributions WHERE year = ?", (year,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No matching contribution recorded for year {year}.")
    return row[0]


def add_two_numbers(a: int, b: int) -> int:  # type: ignore
    """
    Add two integers and return the result.

    Although simple, exposing an addition tool forces multi-step reasoning: an
    agent must retrieve separate annual contribution amounts and then combine
    them using this tool to arrive at the final answer requested in the
    scenario.
    """
    return a + b