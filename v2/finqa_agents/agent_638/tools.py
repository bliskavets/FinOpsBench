import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers (not exposed as tools)                                     #
###############################################################################

def _get_connection():
    """Return a sqlite3 connection to the synthetic finance database.
    The database file is expected to live in the same directory where the
    tools are executed (default name: ``synthetic_finance.db``).
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Make sure the synthetic "
            "database has been generated before calling the tools."
        )
    return sqlite3.connect(DB_PATH)


def _fetch_amount(instrument_keyword: str) -> float:
    """Fetch the *amount_millions* for a single instrument (exact match).

    Parameters
    ----------
    instrument_keyword : str
        The *instrument* column value to look for (case–insensitive full match).

    Returns
    -------
    float
        The amount in millions USD.
    """
    query = """
        SELECT amount_millions
        FROM debt_payments_2006
        WHERE LOWER(instrument) = LOWER(?)
        LIMIT 1;
    """
    with _get_connection() as conn:
        cur = conn.execute(query, (instrument_keyword,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Instrument '{instrument_keyword}' not found in debt_payments_2006 table."
            )
        return float(row[0])

###############################################################################
# Public tools exposed to the agent                                           #
###############################################################################

def get_dealer_remarketable_amount_2006() -> float:
    """Return the 2006 long-term debt payment amount (in millions USD) that is due
    for dealer remarketable securities.
    """
    return _fetch_amount("dealer remarketable securities")


def get_medium_term_notes_amount_2006() -> float:
    """Return the 2006 long-term debt payment amount (in millions USD) that is due
    for medium-term notes.
    """
    return _fetch_amount("medium-term notes")


def compute_ratio(numerator: float, denominator: float, digits: int = 2) -> float:
    """Compute *numerator / denominator* and round to the desired number of digits.

    This tool purposefully separates the arithmetic from the data-retrieval
    tools so that the agent has to compose multiple steps (retrieve → compute).

    Parameters
    ----------
    numerator : float
    denominator : float
    digits : int, optional
        Number of decimal places to round to (default 2).

    Returns
    -------
    float
        The rounded ratio.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute ratio.")
    return round(numerator / denominator, digits)
