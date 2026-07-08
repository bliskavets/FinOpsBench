import os
import sqlite3
from typing import Union

# Location of the database.  The harness that runs the agent will generate the
# DB first (via synthetic_db_generator.py) in the working directory under the
# default name ``synthetic_finance.db``.  If you need to point to another path
# set the environment variable ``FINANCE_DB_PATH``.
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper: internal function – not exposed as a tool – to pull a single numeric
# value from the table.
# ---------------------------------------------------------------------------

def _query_single_value(year: int, column: str) -> Union[int, float]:
    """Return the numeric value from the financial_statement table.

    Parameters
    ----------
    year : int
        Reporting year to query.
    column : str
        Column name to fetch (``net_earnings`` or ``total_assets``).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        f"SELECT {column} FROM financial_statement WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No data found for year {year} and column {column}.")
    return row[0]

# ---------------------------------------------------------------------------
# Public tools that the agent can call
# ---------------------------------------------------------------------------

def get_net_earnings_for_year(year: int) -> float:
    """Return the net earnings (in millions USD) for the specified year."""
    return _query_single_value(year, "net_earnings")


def get_total_assets_for_year(year: int) -> float:
    """Return the total assets (in millions USD) for the specified year."""
    return _query_single_value(year, "total_assets")


def calculate_return_on_assets(net_earnings: float, total_assets: float) -> float:
    """Calculate Return on Assets (ROA) as a percentage with one‐decimal precision.

    ROA = (Net Earnings / Total Assets) * 100
    The function rounds the result to one decimal place and returns it.
    """
    if total_assets == 0:
        raise ZeroDivisionError("Total assets must be non-zero to calculate ROA.")
    roa = (net_earnings / total_assets) * 100
    return round(roa, 1)

__all__ = [
    "get_net_earnings_for_year",
    "get_total_assets_for_year",
    "calculate_return_on_assets",
]