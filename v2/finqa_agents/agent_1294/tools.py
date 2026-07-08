import sqlite3
from typing import List, Union

# Path to the SQLite file that synthetic_db_generator.py creates
DB_PATH = "synthetic_finance.db"


def _get_conn():
    """Internal helper: returns a new sqlite3 connection to the DB."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
#                               PUBLIC TOOLS
# ---------------------------------------------------------------------------

def list_years_with_reported_ending_balance() -> List[int]:
    """
    Return a list of all fiscal years for which the company has a recorded
    ending balance of gross unrecognized tax benefits.

    Typical use-case: An agent first calls this tool to discover what years are
    present in the database, and then iterates over those years with
    `get_ending_balance` to gather the numeric amounts.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM tax_benefit_balances WHERE ending_balance IS NOT NULL ORDER BY year;")
        rows = cur.fetchall()
        # rows is a list of single-element tuples, e.g. [(2008,), (2009,), (2010,)]
        return [r[0] for r in rows]


def get_ending_balance(year: Union[int, str]) -> float:
    """
    Given a fiscal year (e.g. 2010), return the ending balance (in millions)
    of gross unrecognized tax benefits for that year.

    Parameters
    ----------
    year : int | str
        The fiscal year to query.

    Returns
    -------
    float
        The ending balance expressed in millions.  Raises a ValueError if the
        year is not found in the database or if the value is NULL.
    """
    year_int = int(year)
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT ending_balance FROM tax_benefit_balances WHERE year = ?;",
            (year_int,),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(f"No ending balance found for year {year_int}.")
        return float(row[0])