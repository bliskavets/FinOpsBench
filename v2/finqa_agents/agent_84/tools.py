import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# -----------------------------  INTERNAL HELPERS  -----------------------------

def _get_connection():
    """Return a new SQLite connection to the synthetic finance database."""
    return sqlite3.connect(DB_PATH)

# -----------------------------  PUBLIC TOOLS  ---------------------------------

def get_company_sales_for_year(company_name: str, year: int) -> float:
    """
    Return the sales figure (in millions of USD) for the specified company and year.

    Parameters
    ----------
    company_name: str
        Name of the acquired company (case-insensitive).
    year: int
        Fiscal year.

    Returns
    -------
    float
        The sales amount. Raises ValueError if no data is found.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT sales
            FROM company_sales
            WHERE LOWER(company_name) = LOWER(?) AND year = ?
            """,
            (company_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No sales data found for company '{company_name}' in {year}.")
        return float(row[0])

def list_all_companies_for_year(year: int) -> List[str]:
    """
    Return a list with the names of all companies that have a sales entry for the given year.

    This tool is *not* strictly necessary for the target question but can help the
    agent to explore the data set.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT DISTINCT company_name FROM company_sales WHERE year = ?""", (year,)
        )
        return [row[0] for row in cur.fetchall()]

def get_total_sales_for_year(year: int) -> float:
    """
    Return the aggregate sales (in millions of USD) for all companies recorded in the
    database for the specified year. Included to increase the action space.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT SUM(sales) FROM company_sales WHERE year = ?", (year,))
        value = cur.fetchone()[0]
        return float(value) if value is not None else 0.0

# -----------------------------  OPTIONAL ALIASES ------------------------------

# Provide shorter alias that might be discovered by the agent
get_sales = get_company_sales_for_year
