"""tools.py

A curated toolbox for the synthetic finance environment.  All functions here are meant to be
atomic helpers that an autonomous agent can chain together in order to derive the answer to the
question: What was the five-year percentage return on Ball Corporation stock?

Each tool hides the raw SQL layer and exposes a small, purpose–focused capability.  Together they
form a multi-hop path:

1. get_company_id_by_name()            – translate a company name to its internal identifier
2. get_cumulative_return_on_date()     – fetch the cumulative $100-basis return for a single date
3. calculate_percentage_return()       – turn two cumulative values into the final percentage figure
"""

import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # default location – the tests will generate the DB here

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only SQLite connection to the synthetic database."""
    # The URI trick opens the file in read-only mode so tools cannot mutate it accidentally.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_company_id_by_name(company_name: str) -> Optional[int]:
    """Return the internal *id* for the given company name.

    Parameters
    ----------
    company_name : str
        The exact (case-insensitive) company name as stored in the database.

    Returns
    -------
    Optional[int]
        The numeric identifier or *None* if the company does not exist.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM companies WHERE LOWER(name) = LOWER(?) LIMIT 1;",
            (company_name,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_cumulative_return_on_date(company_id: int, date: str) -> Optional[float]:
    """Fetch the cumulative return (base = $100 on 2006-12-31) for *company_id* at *date*.

    Parameters
    ----------
    company_id : int
        The internal identifier obtained from `get_company_id_by_name`.
    date : str (YYYY-MM-DD)
        The year-end date we are interested in, e.g. "2011-12-31".

    Returns
    -------
    Optional[float]
        The cumulative return figure (e.g. 170.70) or *None* if missing.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cumulative_return
            FROM returns
            WHERE company_id = ? AND date = ?
            LIMIT 1;
            """,
            (company_id, date),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


def calculate_percentage_return(start_value: float, end_value: float) -> str:
    """Convert two cumulative return figures into a human-readable percentage.

    The computation follows the convention used in SEC filings: if the initial
    investment is $100 and the final cumulative figure is $170.70, the five-year
    percentage return is (170.70 / 100) * 100 = 170.70%, which rounds to 171%.

    Parameters
    ----------
    start_value : float
        The cumulative return for the first date (should correspond to 100.00).
    end_value : float
        The cumulative return for the last date.

    Returns
    -------
    str
        The rounded percentage string, e.g. "171%".
    """
    if start_value == 0:
        raise ValueError("start_value cannot be zero when computing percentage return")
    pct = round((end_value / start_value) * 100)
    return f"{pct}%"


# A helper that lists the public names of all registered tools so other modules can import them
__all__ = [
    "get_company_id_by_name",
    "get_cumulative_return_on_date",
    "calculate_percentage_return",
]
