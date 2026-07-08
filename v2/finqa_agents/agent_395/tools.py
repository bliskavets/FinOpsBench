import sqlite3
from pathlib import Path

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Helper (internal) – do **not** expose as a tool.
###############################################################################

def _query_metric(year: int, metric: str) -> float:
    """Fetch a numeric metric for a specific year from the SQLite database.

    Parameters
    ----------
    year : int
        The fiscal year (e.g. 2014).
    metric : str
        The metric identifier stored in the database (snake_case).

    Returns
    -------
    float
        The numeric value recorded for that year/metric pair.
    """
    conn = sqlite3.connect(_DB_PATH.as_posix())
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM financial_metrics
        WHERE year = ? AND metric = ?
        """,
        (year, metric),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Metric '{metric}' for year {year} not found in DB.")
    return float(row[0])

###############################################################################
# PUBLIC TOOLS – these are the functions an agent can call.
###############################################################################

def fetch_intersegment_sales(year: int) -> float:
    """Retrieve *Intersegment Sales* for a specific year.

    Examples
    --------
    >>> fetch_intersegment_sales(2014)
    185.0
    """
    return _query_metric(year, "intersegment_sales")


def fetch_total_sales(year: int) -> float:
    """Retrieve *Total Sales* for a specific year.

    Examples
    --------
    >>> fetch_total_sales(2014)
    7536.0
    """
    return _query_metric(year, "total_sales")


def fetch_third_party_sales(year: int) -> float:
    """Retrieve *Third-Party Sales* for a specific year.

    This tool is not necessary for the target calculation, but is provided to
    reflect realistic analyst workflows where multiple revenue figures are
    available. Agents must decide which figure is relevant.
    """
    return _query_metric(year, "third_party_sales")

__all__ = [
    "fetch_intersegment_sales",
    "fetch_total_sales",
    "fetch_third_party_sales",
]