import os
import sqlite3
from typing import Union

# -------------------------------------------------------------
# tools.py
# -------------------------------------------------------------
# A thin abstraction layer over the underlying SQLite database
# produced by `synthetic_db_generator.py`.
# -------------------------------------------------------------
# The agent is expected to compose these helpers to answer the
# question.  Direct SQL access is *not* exposed – the helpers are
# the only interface.
# -------------------------------------------------------------

# Location of the database file.  The test-harness may override this
# by setting the environment variable `SYNTHETIC_DB_PATH`.
_DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Open a read-only connection to the SQLite database."""
    # Using URI mode with `mode=ro` so that accidental writes are prevented.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ------------------------------------------------------------------
# Domain-level helpers
# ------------------------------------------------------------------

def get_index_value(company: str, date: str) -> float:
    """
    Retrieve the cumulative-return index value for a specific company
    on a particular date.

    Parameters
    ----------
    company : str
        The exact company name as stored in the database (case insensitive).
    date : str
        The measurement date in ISO format ``YYYY-MM-DD``.

    Returns
    -------
    float
        The numerical index value (e.g. 201.0).
    """
    query = """
        SELECT index_value
          FROM cumulative_returns
         WHERE lower(company) = lower(?)
           AND date = ?
    """
    with _get_connection() as conn:
        cur = conn.execute(query, (company, date))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No index value found for {company!r} on {date!r}.")
    return float(row[0])


def calculate_percentage_change(start_value: Union[int, float], end_value: Union[int, float]) -> float:
    """
    Compute the percentage change between two index values.

    The result is **not** rounded: callers can decide the formatting
    (e.g. rounding to the nearest integer and appending a percent sign).
    """
    if start_value == 0:
        raise ZeroDivisionError("Start value for percentage change cannot be zero.")
    return (float(end_value) - float(start_value)) / float(start_value) * 100.0
