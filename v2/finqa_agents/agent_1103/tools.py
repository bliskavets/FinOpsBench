import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Internal helper to run a SELECT that returns a single integer cell."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# ------------------ Public Tools ------------------ #

def get_net_sales_for_year(year: int) -> int:
    """
    Retrieve the net sales (in millions USD) for the Electronic Systems segment for the provided fiscal year.
    Example usage:
        >>> get_net_sales_for_year(2009)
        13532
    """
    value = _fetch_single_value(
        "SELECT net_sales FROM electronic_systems_financials WHERE year = ?;",
        (year,),
    )
    if value is None:
        raise ValueError(f"No net sales data available for year {year}")
    return value


def get_operating_profit_for_year(year: int) -> int:
    """
    Retrieve the operating profit (in millions USD) for the Electronic Systems segment for the provided fiscal year.
    Example usage:
        >>> get_operating_profit_for_year(2009)
        1660
    """
    value = _fetch_single_value(
        "SELECT operating_profit FROM electronic_systems_financials WHERE year = ?;",
        (year,),
    )
    if value is None:
        raise ValueError(f"No operating profit data available for year {year}")
    return value


def list_available_years() -> list:
    """
    Return a list of fiscal years for which we have financial data. This tool is not strictly
    required to answer the question but may help an agent discover valid inputs for other tools.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute("SELECT year FROM electronic_systems_financials ORDER BY year;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()
