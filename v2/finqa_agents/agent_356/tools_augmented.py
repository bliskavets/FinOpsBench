import sqlite3
from typing import List, Tuple, Optional

# Path to the augmented database produced by synthetic_db_generator_augmented.py
DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers
###############################################################################

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a SELECT and fetch all rows (thin wrapper)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run a SELECT expected to return exactly one row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

###############################################################################
# Public tool-API (visible to the agent)
###############################################################################

def list_major_rating_agencies() -> List[str]:
    """
    Return the names of rating agencies that are flagged as *major* in the database.

    Output example
    --------------
    ["Moody's", 'S&P']
    """
    rows = _fetchall(
        "SELECT name FROM agencies WHERE is_major = 1 ORDER BY agency_id"
    )
    return [r[0] for r in rows]


def list_all_rating_agencies() -> List[str]:
    """
    Return the names of *all* rating agencies in the database (major & non-major).
    This can be useful for sanity checks but may include irrelevant agencies.
    """
    rows = _fetchall("SELECT name FROM agencies ORDER BY agency_id")
    return [r[0] for r in rows]


def get_collateral_payment_for_agency(year: int, agency_name: str, notch_level: int) -> int:
    """
    Retrieve the additional collateral / termination payment (in millions) that could
    have been called for *agency_name* in *year* if a *notch_level*-notch downgrade
    occurred.

    Parameters
    ----------
    year : int
        Year-end reporting date (e.g. 2012).
    agency_name : str
        Exact name of the rating agency (must exist in the DB).
    notch_level : int
        Downgrade severity measured in rating notches (1 = one-notch, 2 = two-notch).

    Returns
    -------
    int
        Payment amount in millions.
    """
    row = _fetchone(
        """
        SELECT di.payment_millions
        FROM downgrade_impacts AS di
        JOIN agencies AS a ON a.agency_id = di.agency_id
        WHERE di.year = ? AND a.name = ? AND di.notch_id = ?
        """,
        (year, agency_name, notch_level),
    )
    if row is None:
        raise ValueError(
            f"No payment record for agency '{agency_name}', year {year}, notch {notch_level}."
        )
    return row[0]


def get_total_collateral_payment_all_agencies(year: int, notch_level: int) -> int:
    """
    Return the *aggregate* additional collateral / termination payments (in millions)
    across *all* agencies (major + non-major) for a given *year* and *notch_level*.
    Note: this MAY differ from the official disclosed figure if non-major agencies
    are not part of management's headline disclosure.
    """
    row = _fetchone(
        """
        SELECT SUM(payment_millions)
        FROM downgrade_impacts
        WHERE year = ? AND notch_id = ?
        """,
        (year, notch_level),
    )
    return row[0] if row and row[0] is not None else 0


def list_available_years() -> List[int]:
    """Return all distinct years for which downgrade impact data exist."""
    rows = _fetchall("SELECT DISTINCT year FROM downgrade_impacts ORDER BY year")
    return [r[0] for r in rows]
