import sqlite3
from typing import List

# All tools work on the same local SQLite file that is produced by
# `synthetic_db_generator.py`. If the file is not found, the caller
# will immediately receive an exception.
DB_PATH = "synthetic_finance.db"


def _fetch_one(query: str, params: tuple = ()):  # internal helper
    """Execute a SELECT that is expected to return exactly one row & col."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query: %s" % query)
        return row[0]


# ---------------------------------------------------------------------------
# TOOLS  ── These functions are visible to the agent.
# ---------------------------------------------------------------------------

def get_commitment_amount_2017(category: str) -> int:
    """
    Return the dollar amount (in millions) of the requested commitment *category*
    as of December 31, 2017.

    Parameters
    ----------
    category : str
        A textual description of the commitment type, e.g. "credit card lines".

    Returns
    -------
    int
        The amount in millions of USD (e.g. 678300 for $678,300 million).
    """
    return int(
        _fetch_one(
            "SELECT amount_2017 FROM commitments WHERE LOWER(category)=LOWER(?)", (category,)
        )
    )


def list_all_categories() -> List[str]:
    """
    Return a list with the names of all commitment categories that are available
    in the database. (Useful for exploration.)
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT category FROM commitments ORDER BY category")
        return [row[0] for row in cur.fetchall()]


def get_total_commitments_2017() -> int:
    """
    Convenience wrapper that returns the *total* credit commitments amount for
    2017 (in millions of dollars).
    """
    return get_commitment_amount_2017("total")


def calculate_percentage(part: int, whole: int, round_to_int: bool = True) -> str:
    """
    Compute the percentage that *part* represents of *whole*.

    If *round_to_int* is True the result is rounded to the nearest whole number
    and returned as a string with a '%' suffix (e.g. "69%"). Otherwise the raw
    floating value is returned as a string with two-decimal precision.
    """
    if whole == 0:
        raise ValueError("Cannot divide by zero when calculating percentage.")
    pct = (part / whole) * 100
    if round_to_int:
        return f"{round(pct)}%"
    return f"{pct:.2f}%"