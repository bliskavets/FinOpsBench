import sqlite3
from pathlib import Path
from typing import List, Tuple

# Path to the database file that synthetic_db_generator.py produces.
# All tools assume the DB lives in the current working directory with this name.
DB_PATH = Path("synthetic_finance.db")

#######################################################################
# Utility layer (private helpers – **not** exposed as tools)          #
#######################################################################

def _open_connection():
    """Return a read-only sqlite3 connection to the finance database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH.resolve()} – make sure to run the "
            "synthetic_db_generator first."
        )
    # uri=open_mode=ro keeps the database safe from writes by the agent
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def _fetchall(query: str, parameters: Tuple = ()):  # helper for brevity
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute(query, parameters)
    rows = cur.fetchall()
    conn.close()
    return rows

#######################################################################
# Public tools                                                         #
#######################################################################

def list_all_companies() -> List[str]:
    """Return a list with the *exact* names of all companies in the database.

    A user can inspect this list to learn the canonical name that must be
    supplied to the other tools (e.g., "delphi automotive plc")."""
    rows = _fetchall("SELECT name FROM companies ORDER BY name ASC")
    return [r[0] for r in rows]


def get_stock_price(company_name: str, iso_date: str) -> float:
    """Return the price index value for a company on a specific date.

    Parameters
    ----------
    company_name : str
        The *exact* company name as returned by `list_all_companies`.
    iso_date : str
        Date in ISO format YYYY-MM-DD (e.g., "2015-12-31").

    Returns
    -------
    float
        The price/index value stored for that company on that date.

    Raises
    ------
    ValueError
        If the company or date is not present in the database.
    """
    rows = _fetchall(
        """
        SELECT sp.price_value
        FROM stock_prices sp
        JOIN companies c ON c.id = sp.company_id
        WHERE c.name = ? AND sp.price_date = ?
        """,
        (company_name, iso_date),
    )
    if not rows:
        raise ValueError(
            f"No price found for company '{company_name}' on date '{iso_date}'."
        )
    return rows[0][0]


__all__ = [
    "list_all_companies",
    "get_stock_price",
]