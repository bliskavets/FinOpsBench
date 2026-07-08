import os
import sqlite3
from typing import Optional

"""
A collection of high-level helper functions ("tools") that allow an
agent to retrieve specific information from the *synthetic_finance.db*
SQLite database **without** exposing raw SQL access.

Only the abstractions required to eventually answer the question

    "As of January 31, 2009 what percentage of employees are members of
    International Brotherhood of Electrical Workers?"

are provided.  The idea is that an agent must combine the results of
multiple tools (at least two hops) to obtain the final answer.

The database file location can be overridden by setting the environment
variable ``DB_PATH``.  If it is not set the default name
``synthetic_finance.db`` (created by *synthetic_db_generator.py*) is
used.
"""

_DB_PATH: str = os.getenv("DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *new* SQLite connection to the synthetic finance DB."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' does not exist. Make sure you have run the generator."
        )
    # We open the connection in read-only mode for safety.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_total_employees(company_name: str, snapshot_date: str) -> int:
    """Return the total head-count for *company_name* at *snapshot_date*.

    Parameters
    ----------
    company_name : str
        Name of the company as stored in the database (case insensitive).
    snapshot_date : str
        Date of the snapshot in ISO-8601 format (YYYY-MM-DD).

    Returns
    -------
    int
        Total number of employees for that company on the specified date.

    Raises
    ------
    ValueError
        If no snapshot can be found that matches the criteria.
    """
    query = (
        "SELECT total_employees FROM company_snapshot "
        "WHERE lower(company_name) = lower(?) AND snapshot_date = ? LIMIT 1"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (company_name, snapshot_date))
        row: Optional[tuple] = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No total employee information found for {company_name} on {snapshot_date}."
            )
        return int(row[0])


def get_union_employee_count(
    company_name: str, union_name: str, snapshot_date: str
) -> int:
    """Return the number of *employees* represented by *union_name* at *company_name* on *snapshot_date*.

    This function performs a JOIN internally so that callers do not need
    to know the database layout.

    Parameters
    ----------
    company_name : str
        Name of the company (case insensitive).
    union_name : str
        Name of the labour union (case insensitive).
    snapshot_date : str
        Snapshot date in ISO-8601 format (YYYY-MM-DD).

    Returns
    -------
    int
        Number of employees represented by the specified union.

    Raises
    ------
    ValueError
        If the (company, date, union) combination is not found.
    """
    query = (
        "SELECT uc.employees FROM union_contracts uc "
        "JOIN company_snapshot cs ON uc.company_id = cs.company_id "
        "WHERE lower(cs.company_name) = lower(?) AND cs.snapshot_date = ? "
        "AND lower(uc.union_name) = lower(?) LIMIT 1"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (company_name, snapshot_date, union_name))
        row: Optional[tuple] = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No union employee information found for union '{union_name}' "
                f"at {company_name} on {snapshot_date}."
            )
        return int(row[0])
