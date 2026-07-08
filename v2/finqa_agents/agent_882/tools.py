import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # Default path where the synthetic DB generator stores the file


def _query_single_value(category: str, year: int) -> Union[int, float]:
    """Internal helper that fetches the numeric value for a (category, year) pair.

    It abstracts away all SQL details so that tools exposed to the agent remain
    clean, high-level functions.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value FROM financials
        WHERE category = ? AND year = ?
        """,
        (category.lower(), year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data found for category '{category}' and year {year}.")
    return row[0]


# ============== Public tools to be used by the agent ==============


def get_equity_securities_net_revenue(year: int) -> Union[int, float]:
    """Return the net revenues attributable to Equity Securities (in millions USD) for the given year."""
    return _query_single_value("equity securities", year)


def get_total_net_revenues(year: int) -> Union[int, float]:
    """Return the Total Net Revenues for the Investing & Lending segment (in millions USD) for the given year."""
    return _query_single_value("total net revenues", year)
