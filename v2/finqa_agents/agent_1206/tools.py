import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"  # default path created by synthetic_db_generator.py


# ---------------------------------------------------------------------------
# Low-level helper
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = _DB_PATH) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic finance database.

    The connection is opened in read-only mode to prevent accidental writes by
    an agent. If the database file does not exist an exception will be raised.
    """
    # URI format for read-only connection
    uri_path = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)


# ---------------------------------------------------------------------------
# Public tool functions (these are exposed to the agent)
# ---------------------------------------------------------------------------

def get_fx_transaction_gain_loss(company: str, year: int, db_path: str = _DB_PATH) -> int:
    """
    Retrieve the foreign-currency transaction gain (positive number) or loss
    (negative number) in *millions* for the specified company and calendar year.

    Parameters
    ----------
    company : str
        Name of the legal entity / geographic segment. Case-insensitive.
    year : int
        Four-digit calendar year (e.g., 2015).

    Returns
    -------
    int
        Signed amount expressed in millions of USD.

    Example
    -------
    >>> get_fx_transaction_gain_loss("AES Corporation", 2015)
    -31
    """
    company_lc = company.lower()
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
              FROM fx_transaction_gains
             WHERE lower(company) = ? AND year = ?
            """,
            (company_lc, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data found for company '{company}' and year {year}.")
        return row[0]


def list_years_with_fx_data(company: str, db_path: str = _DB_PATH) -> List[int]:
    """
    Return a sorted list of calendar years for which foreign-currency transaction
    data is available for the given company.
    """
    company_lc = company.lower()
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT year
              FROM fx_transaction_gains
             WHERE lower(company) = ?
            """,
            (company_lc,),
        )
        years = [row[0] for row in cur.fetchall()]
    return sorted(years)


def compute_change(value_from: int, value_to: int) -> int:
    """
    Compute the arithmetic change between two signed amounts (in millions).

    The formula used is:  value_to − value_from

    Parameters
    ----------
    value_from : int
        Amount in the initial year.
    value_to : int
        Amount in the later year.

    Returns
    -------
    int
        The change in millions.
    """
    return value_to - value_from
