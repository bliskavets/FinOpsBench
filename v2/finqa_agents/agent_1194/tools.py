import sqlite3
from pathlib import Path
from typing import Union

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
# NOTE:  All tools assume the SQLite database was generated beforehand via
#        `synthetic_db_generator.py` and lives at the project root under the
#        default filename below.  If you change the location or filename of
#        the database, modify DB_PATH accordingly.
# ---------------------------------------------------------------------------

DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Helper (internal-use) function
# ---------------------------------------------------------------------------

def _query_single_float(sql: str, params: tuple) -> float:
    """Execute *sql* with *params* and return the first column of the first row.

    A small utility used by the user-facing tools so that the database access
    code is written only once and is easy to audit.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite DB at '{DB_PATH}', but it does not exist. "
            "Run synthetic_db_generator.py first."
        )

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for parameters " + str(params))
        return float(row[0])


# ---------------------------------------------------------------------------
# Public tools (these are exposed to the agent)
# ---------------------------------------------------------------------------


def fetch_grant_date_fair_value(year: Union[int, str]) -> float:
    """Return the grant-date fair value per share for *year*.

    Parameters
    ----------
    year : int | str
        A calendar year (e.g., 2018).

    Returns
    -------
    float
        The grant-date fair value per share, expressed in USD.

    Example
    -------
    >>> fetch_grant_date_fair_value(2018)
    73.62
    """
    sql = "SELECT grant_date_fair_value FROM grant_fair_values WHERE year = ?;"
    return _query_single_float(sql, (int(year),))


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Return the percentage change from *old_value* to *new_value*.

    The result is positive if the value increased and negative if it
    decreased.

    Example
    -------
    >>> calculate_percentage_change(73.62, 72.81)
    1.113943...  # ≈ 1.1 % increase
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    return (new_value - old_value) / old_value * 100.0
