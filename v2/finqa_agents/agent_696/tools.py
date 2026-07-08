import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # every tool will use the same database file


def _fetch_one(query: str, params: tuple):
    """Internal helper to execute SELECT that must return exactly one row with one column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query: %s with params %s" % (query, params))
    return row[0]


# ===============  TOOLS AVAILABLE TO THE AGENT  ==================

def get_financial_metric_value(company: str, year: int, metric: str) -> float:
    """Return the numeric value (in millions of dollars) for a specific metric of a company in a given year.

    Parameters
    ----------
    company : str
        Exact name of the company (must match entry in the database).
    year : int
        Four-digit year (e.g., 2016).
    metric : str
        Financial metric to retrieve. Example: "net_revenue", "operating_income".

    Returns
    -------
    float
        The stored value for that metric, expressed in millions of dollars.
    """
    query = (
        "SELECT value_millions FROM financials "
        "WHERE company = ? AND year = ? AND metric = ?"
    )
    return float(_fetch_one(query, (company, year, metric)))


def subtract_numbers(minuend: float, subtrahend: float) -> float:
    """Subtract two numbers and return the result.

    The function performs `minuend - subtrahend` so that it can be applied
    to compute year-over-year changes or any other difference needed.
    """
    return minuend - subtrahend


def list_available_metrics(company: str) -> List[str]:
    """Return a list of unique financial metrics stored for a given company.

    This auxiliary tool can help exploration but is *not* directly required
    to solve the current question. It may, however, divert shallow agents.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT DISTINCT metric FROM financials WHERE company = ?",
        (company,),
    )
    metrics = [row[0] for row in cur.fetchall()]
    conn.close()
    return metrics
