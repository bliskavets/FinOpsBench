import sqlite3
from typing import Optional, List, Tuple

DB_PATH = "synthetic_finance.db"  # default path used by the DB generator

# ------------- Low-level internal helper (not exposed as a tool) ------------- #

def _fetch_single_value(query: str, params: Tuple) -> Optional[float]:
    """Utility function to fetch a single (float) value from the database."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# --------------------------------- Tools ------------------------------------ #

def list_acquisition_dates() -> List[str]:
    """Return a list of all acquisition dates available in the database.

    Dates are returned as ISO-8601 strings (YYYY-MM-DD).
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT acquisition_date FROM acquisitions ORDER BY acquisition_date")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_purchase_price_million(acquisition_date: str) -> Optional[float]:
    """Return the purchase price (in millions USD) for a given acquisition date.

    Parameters
    ----------
    acquisition_date : str
        The acquisition date in the format YYYY-MM-DD.

    Returns
    -------
    float | None
        Purchase price in millions, or None if the date is not found.
    """
    query = "SELECT purchase_price_million FROM acquisitions WHERE acquisition_date = ?"
    return _fetch_single_value(query, (acquisition_date,))


def get_net_tangible_assets_million(acquisition_date: str) -> Optional[float]:
    """Return the net tangible assets acquired (in millions USD) for a given acquisition date.

    Parameters
    ----------
    acquisition_date : str
        The acquisition date in the format YYYY-MM-DD.

    Returns
    -------
    float | None
        Net tangible assets in millions, or None if the date is not found or value is NULL.
    """
    query = "SELECT net_tangible_assets_million FROM acquisitions WHERE acquisition_date = ?"
    return _fetch_single_value(query, (acquisition_date,))
