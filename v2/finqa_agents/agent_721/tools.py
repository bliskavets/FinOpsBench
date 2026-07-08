import sqlite3
from pathlib import Path
from typing import List, Optional

# Path to the synthetic database.  All tools assume the DB was already
# created by `synthetic_db_generator.py` in the current working directory.
_DB_PATH = Path("synthetic_finance.db")


def _get_conn() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    # The URI format with mode=ro opens the database read-only.  If the file
    # does not exist, sqlite3 will raise an exception – this is helpful during
    # debugging because it surfaces the error early.
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#                               TOOL 1
# ---------------------------------------------------------------------------

def list_company_report_dates(company: str) -> List[str]:
    """Return all report dates that exist for the given company, sorted.

    Example use-case:  an agent can call this once to discover what dates are
    available in the dataset before deciding which particular date to query
    in detail with other tools.
    """
    query = """
        SELECT report_date
        FROM stock_cumulative_return
        WHERE company = ?
        ORDER BY report_date
    """
    with _get_conn() as conn:
        rows = conn.execute(query, (company,)).fetchall()
    # Each row is a tuple like ("2012-10-28",)
    return [row[0] for row in rows]


# ---------------------------------------------------------------------------
#                               TOOL 2
# ---------------------------------------------------------------------------

def get_cumulative_return(company: str, report_date: str) -> Optional[float]:
    """Return the cumulative return index value for the company on a date.

    If the (company, report_date) pair is not present, the function returns
    `None`.
    """
    query = """
        SELECT index_value
        FROM stock_cumulative_return
        WHERE company = ? AND report_date = ?
    """
    with _get_conn() as conn:
        row = conn.execute(query, (company, report_date)).fetchone()
    return row[0] if row else None


# ---------------------------------------------------------------------------
#                               TOOL 3
# ---------------------------------------------------------------------------

def get_first_report_date_in_year(company: str, year: int) -> Optional[str]:
    """Return the earliest report date for the given company in a calendar year.

    This helper is useful in scenarios where the question references a year
    (e.g., "investment was made in 2012") but the underlying data is stored
    with specific dates.  If no date exists for the requested year, `None`
    is returned.
    """
    year_prefix = f"{year:04d}-"
    query = """
        SELECT report_date
        FROM stock_cumulative_return
        WHERE company = ? AND report_date LIKE ?
        ORDER BY report_date
        LIMIT 1
    """
    with _get_conn() as conn:
        row = conn.execute(query, (company, f"{year_prefix}%")).fetchone()
    return row[0] if row else None


# Make the list of public symbols explicit (helps static analysis & agents)
__all__ = [
    "list_company_report_dates",
    "get_cumulative_return",
    "get_first_report_date_in_year",
]