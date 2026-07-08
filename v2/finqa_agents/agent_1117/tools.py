import sqlite3
from functools import lru_cache

_DB_PATH = "synthetic_finance.db"


def _ensure_connection():
    """Return a cached SQLite connection to the synthetic finance DB."""
    # we do not want to open & close connections for every call – cache it
    if not hasattr(_ensure_connection, "_conn"):
        _ensure_connection._conn = sqlite3.connect(_DB_PATH)
    return _ensure_connection._conn


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def get_note_rate_percent(note_name: str, year: int) -> float:
    """
    Return the coupon / interest rate (in percent) for the given note issue
    and fiscal year.

    Parameters
    ----------
    note_name : str
        A descriptive name that identifies the note issue.  Must exactly
        match the `name` column in the DB (case-insensitive comparison is
        applied).
    year : int
        The fiscal year for which the data is requested (e.g. 2005).

    Returns
    -------
    float
        The interest rate expressed in percent (e.g. 7.125 for 7.125%).
    """
    conn = _ensure_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT rate_percent
        FROM   notes
        WHERE  lower(name) = lower(?)
          AND  year = ?
        LIMIT 1;
        """,
        (note_name, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No rate found for note '{note_name}' in year {year}.")
    return row[0]


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def get_note_principal_million(note_name: str, year: int) -> float:
    """
    Return the principal amount outstanding (in millions of USD) for the
    specified note issue and fiscal year.

    Parameters
    ----------
    note_name : str
        Name of the note issue (case-insensitive).
    year : int
        Fiscal year (e.g. 2005).

    Returns
    -------
    float
        Principal outstanding expressed directly in millions of USD.
    """
    conn = _ensure_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT principal_million
        FROM   notes
        WHERE  lower(name) = lower(?)
          AND  year = ?
        LIMIT 1;
        """,
        (note_name, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No principal amount found for note '{note_name}' in year {year}."
        )
    return row[0]


# ---------------------------------------------------------------------------
# Tool 3
# ---------------------------------------------------------------------------

def calculate_annual_interest_expense(principal_million: float, rate_percent: float) -> float:
    """
    Calculate the annual interest expense for a given principal and coupon rate.

    Parameters
    ----------
    principal_million : float
        Principal amount expressed in millions of USD.
    rate_percent : float
        Interest rate expressed in percent (e.g. 7.125 for 7.125%).

    Returns
    -------
    float
        Annual interest expense expressed in millions of USD, rounded to one
        decimal place to mirror typical financial-statement precision.
    """
    expense = principal_million * (rate_percent / 100.0)
    # Round to one decimal – financial footnotes often show 0.1 precision
    return round(expense, 1)
