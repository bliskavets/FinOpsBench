import sqlite3
from pathlib import Path
from functools import lru_cache

# ---------------------------------------------------------------------------
# Utility – open a single read-only connection that all tools can share. We
# purposefully hide SQL behind the helper functions below so the agent cannot
# query the database directly.
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached sqlite3 connection to the synthetic finance DB (read-only)."""
    # SQLite URI with immutable=1 forces the DB to be opened read-only which is
    # enough for our deterministic environment.
    uri = f"file:{_DB_PATH.as_posix()}?immutable=1"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# TOOL 1 – obtain the amount of stock-option grants for a particular executive
# and year.
# ---------------------------------------------------------------------------

def get_option_grant_count(executive_name: str, grant_year: int) -> int:
    """Return the number of stock-option shares granted.

    Parameters
    ----------
    executive_name : str
        Name of the executive *exactly* as stored in the DB (case-insensitive
        match is performed).
    grant_year : int
        Year of the grant (e.g. 2008).

    Returns
    -------
    int
        Number of option shares granted to the executive during the specified
        year.  If no record exists, 0 is returned.
    """
    con = _get_connection()
    cur = con.execute(
        """
        SELECT options_granted
        FROM stock_option_grants
        WHERE lower(executive_name) = lower(?) AND grant_year = ?
        """,
        (executive_name, grant_year),
    )
    row = cur.fetchone()
    return int(row[0]) if row else 0


# ---------------------------------------------------------------------------
# TOOL 2 – obtain the exercise price for stock options granted in a given year.
# ---------------------------------------------------------------------------

def get_exercise_price(grant_year: int) -> float:
    """Return the exercise price (in USD) for stock-option grants of *grant_year*."""
    con = _get_connection()
    cur = con.execute(
        "SELECT exercise_price FROM option_pricing WHERE grant_year = ?",
        (grant_year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No pricing information for year {grant_year}")
    return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 3 – pure helper to compute the monetary value in millions.
# ---------------------------------------------------------------------------

def compute_value_in_millions(option_count: int, exercise_price: float) -> float:
    """Return *option_count* × *exercise_price* converted to millions of dollars.

    The result is rounded to one decimal place to be consistent with the report
    formatting used in the scenario.
    """
    return round(option_count * exercise_price / 1_000_000, 1)


# If desired by external code (e.g. the agent) — explicitly export the tools.
__all__ = [
    "get_option_grant_count",
    "get_exercise_price",
    "compute_value_in_millions",
]
