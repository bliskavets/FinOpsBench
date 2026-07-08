import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def _query_single_value(sql: str, params: tuple = ()) -> float:
    """Internal helper that executes a SQL query expected to return a single numeric value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return float(row[0])


def get_net_loss_reclassified(year: int) -> float:
    """
    Return the net loss on commodity positions reclassified from unallocated corporate items
    to segment operating profit for the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year for which to obtain the value (e.g., 2019).

    Returns
    -------
    float
        Net loss (in millions of dollars).  Positive values denote losses; negative values denote gains.
    """
    sql = """
        SELECT net_loss_reclassified
        FROM commodity_position_reclass
        WHERE year = ?
    """
    return _query_single_value(sql, (year,))


def list_fiscal_years(start_year: int, end_year: int) -> List[int]:
    """
    Return an inclusive list of fiscal years between start_year and end_year, ascending.
    This utility can be combined with other tools to compute aggregates across years.

    Example
    -------
    >>> list_fiscal_years(2017, 2019)
    [2017, 2018, 2019]
    """
    if start_year > end_year:
        raise ValueError("start_year must not exceed end_year")
    return list(range(start_year, end_year + 1))
