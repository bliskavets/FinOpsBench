import sqlite3
import os
from typing import Optional

# Default database file name. The evaluation harness can override this by
# setting the FINANCE_DB_PATH environment variable.
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _run_query(query: str, params: Optional[tuple] = None):
    """Internal helper to execute a read-only SELECT query against the
    synthetic finance database and return the first row.
    """
    if params is None:
        params = ()

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


# ------------- TOOLS AVAILABLE TO THE AGENT -----------------

def get_number_of_shares_purchased(year: int) -> int:
    """Return the number of shares employees purchased under the ESPP in the
    given calendar **year**.

    Parameters
    ----------
    year : int
        The four-digit year (e.g., 2009) for which to retrieve the share
        quantity.

    Returns
    -------
    int
        Total shares purchased by employees during that year.
    """
    row = _run_query(
        "SELECT shares_purchased FROM employee_stock_purchases WHERE year = ?;",
        (year,),
    )
    if row is None:
        raise ValueError(f"No ESPP record found for year {year}.")
    return int(row[0])


def get_weighted_average_share_price(year: int) -> float:
    """Return the weighted-average price per share (in USD) that employees paid
    for the company’s stock through the ESPP in the specified **year**.

    Parameters
    ----------
    year : int
        The four-digit year (e.g., 2009) for which to retrieve the weighted
        average purchase price.

    Returns
    -------
    float
        Weighted-average price per share in U.S. dollars.
    """
    row = _run_query(
        "SELECT weighted_avg_price FROM employee_stock_purchases WHERE year = ?;",
        (year,),
    )
    if row is None:
        raise ValueError(f"No ESPP record found for year {year}.")
    return float(row[0])


# Optional helper tool to aid multi-hop reasoning

def dollars_to_millions(amount_in_dollars: float) -> float:
    """Convert an amount denominated in U.S. dollars to millions of dollars.

    This utility intentionally sits as a separate tool so that an agent may
    need to chain: retrieve raw dollar figure → convert to millions → format
    the final answer.
    """
    return amount_in_dollars / 1_000_000
