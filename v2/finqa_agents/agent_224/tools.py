import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path("synthetic_finance.db")


def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Internal helper to run a scalar SELECT (returns None if no row)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        return None
    return int(row[0])


def get_total_authorized_shares_for_year(fiscal_year: int) -> Optional[int]:
    """
    Return the total number of PNC common shares authorised for future
    issuance under equity-compensation plans for the given fiscal year.
    Parameters
    ----------
    fiscal_year : int
        The year (e.g., 2011).

    Returns
    -------
    int | None
        The total authorised shares, or None if the year is missing.
    """
    query = (
        "SELECT total_authorized_shares "
        "FROM equity_compensation "
        "WHERE fiscal_year = ?"
    )
    return _fetch_single_value(query, (fiscal_year,))


def get_shares_issued_from_treasury_for_year(fiscal_year: int) -> Optional[int]:
    """
    Return the quantity of shares issued from treasury stock in connection
    with stock-option exercise activity for the specified year.
    Parameters
    ----------
    fiscal_year : int
        The year of interest.

    Returns
    -------
    int | None
        The number of treasury shares issued, or None if unavailable.
    """
    query = (
        "SELECT shares_issued_from_treasury "
        "FROM equity_compensation "
        "WHERE fiscal_year = ?"
    )
    return _fetch_single_value(query, (fiscal_year,))


def list_available_fiscal_years() -> list[int]:
    """
    Utility tool: list every fiscal year currently stored in the database.
    This can help an agent discover which years are queryable before asking
    for concrete values.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT fiscal_year FROM equity_compensation ORDER BY fiscal_year;")
    years = [int(r[0]) for r in cur.fetchall()]
    conn.close()
    return years
