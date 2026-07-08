import sqlite3
from typing import List, Dict

"""
A minimal collection of high-level helper functions ("tools") that an agent can
call.  The agent does **not** access the SQLite database directly – instead it
relies on the abstractions defined below.  Only the functionality required to
ultimately compute the average interest-income figure for 2017 & 2018 is
exposed, but we purposefully separate concerns so that the solution must be
assembled in multiple steps.

The database file is expected to have been created beforehand by
`synthetic_db_generator.py` and to reside at the default location
`synthetic_finance.db` in the current working directory.  (The path can be
changed by setting the global constant `DB_PATH` before import.)
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers – *not* exposed to the agent.
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only SQLite connection to the synthetic database."""
    # `uri=True` allows us to open in read-only mode using the file URI scheme.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tool functions (these are what the agent will see and can invoke).
# ---------------------------------------------------------------------------

def list_interest_income_years() -> List[int]:
    """Return all fiscal years for which we have interest-income data."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM interest_income ORDER BY year ASC;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_interest_income_for_year(year: int) -> float:
    """Return the interest income (in millions of USD) for the given fiscal year."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM interest_income WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No interest-income data found for fiscal year {year}.")
    return float(row[0])


# An extra helper that *could* be handy but is not strictly necessary.  By
# exposing it we encourage agents to think about multiple possible pathways.

def get_interest_income_summary() -> Dict[int, float]:
    """Return a mapping {year -> interest-income} for all available years."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year, amount FROM interest_income;")
        data = {int(year): float(amount) for year, amount in cur.fetchall()}
    return data
