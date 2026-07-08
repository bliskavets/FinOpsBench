import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# -----------------------------  DB helper  -----------------------------

def _fetch_single_value(query: str, params: tuple) -> int:
    """Internal helper to fetch a single integer value from the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for the query provided.")
    return int(row[0])

# -----------------------------  Public tools  -----------------------------

def list_available_financial_metrics() -> List[str]:
    """Return a list of all financial metrics stored in the database.

    The agent can use this tool to discover which metrics are present before
    attempting to fetch a specific value for a particular year.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cur.fetchall()]
    conn.close()
    # Currently only one metric table exists but exposing this list makes the
    # environment scalable and forces the agent to reason a bit.
    return tables


def get_metric_value(metric_name: str, year: int) -> int:
    """Fetch the value (in millions) of a given metric for the specified year.

    Parameters
    ----------
    metric_name : str
        Name of the metric table in the database (e.g., "risk_weighted_assets").
    year : int
        Four‐digit year for which the metric value is requested.

    Returns
    -------
    int
        The metric value expressed in millions of dollars.
    """
    query = f"SELECT value_millions FROM {metric_name} WHERE year = ?;"
    return _fetch_single_value(query, (year,))


def compute_difference(later_year_value: int, earlier_year_value: int) -> int:
    """Return the arithmetic difference between two yearly values.

    The function simply subtracts the earlier year value from the later year value.
    """
    return later_year_value - earlier_year_value
