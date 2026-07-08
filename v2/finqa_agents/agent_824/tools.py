"""
Tools for interacting with the synthetic finance database (initial version)
--------------------------------------------------------------------------
Each tool is a simple wrapper around SQL queries or elementary calculations.
They are meant to be composed by an agent so that the final answer can be
reached in multiple steps.

Naming convention: tools are written in verb-object form so their purpose is
clear to the agent (e.g. `get_employee_count`).

IMPORTANT:  All tools hide direct SQL from the agent.  The agent can only call
high-level helper functions defined below.
"""

import sqlite3
from typing import Optional

_DB_PATH_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper (internal) — NOT exposed as tools for the agent, thus not documented
# ---------------------------------------------------------------------------

def _open_conn(db_path: str):
    """Create a read-only SQLite connection."""
    # SQLite URI trick to open the DB in read-only mode so an agent cannot
    # accidentally mutate it (this is optional but nice for safety).
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_employee_count(year: int, db_path: str = _DB_PATH_DEFAULT) -> int:
    """
    Retrieve the total number of employees for the specified *year*.

    Parameters
    ----------
    year : int
        Fiscal year for which the employee head-count is requested.
    db_path : str, optional
        Path to the SQLite database.  Defaults to `synthetic_finance.db`.

    Returns
    -------
    int
        The number of employees recorded for the given year.
    """
    with _open_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT num_employees FROM company_metrics WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No employee data found for year {year}.")
    return row[0]


def calculate_percentage_growth(old_value: float, new_value: float) -> float:
    """
    Calculate the percentage growth between two numeric values.

    Parameters
    ----------
    old_value : float
        The reference (base) value.
    new_value : float
        The value in the next time period.

    Returns
    -------
    float
        Growth rate expressed as *percentage* (e.g. 2.3 means 2.3%).
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when computing growth rate.")
    return (new_value - old_value) / old_value * 100.0
