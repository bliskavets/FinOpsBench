import sqlite3
from typing import List, Dict, Any

DB_PATH = "synthetic_finance.db"


def _dict_factory(cursor, row):
    """Convert SQLite rows to dictionaries keyed by column name."""
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


def list_all_fiscal_years() -> List[str]:
    """Return a list of all fiscal years for which allowance activity data is recorded.

    Example:
        >>> list_all_fiscal_years()
        ['2006', '2005', '2004']
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT fiscal_year FROM allowance_activity ORDER BY fiscal_year DESC")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_allowance_activity(year: str) -> Dict[str, Any]:
    """Return all allowance activity metrics for a given fiscal year.

    Parameters
    ----------
    year : str
        Four-digit fiscal year string, e.g., "2006".

    Returns
    -------
    Dict[str, Any]
        A dictionary with keys: fiscal_year, beginning_balance, charged_to_costs, deductions, ending_balance.
        If the year does not exist, an empty dictionary is returned.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = _dict_factory
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM allowance_activity WHERE fiscal_year = ? LIMIT 1", (year,)
    )
    row = cur.fetchone() or {}
    conn.close()
    return row