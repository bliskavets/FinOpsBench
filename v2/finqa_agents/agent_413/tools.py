import sqlite3
from functools import lru_cache
from typing import List, Tuple, Optional

# Path to the SQLite database that synthetic_db_generator.py creates.
DB_PATH = "synthetic_finance.db"

###########################################################################
# Internal DB helpers (not exposed as tools, but re-used by the tools).
###########################################################################

@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Access columns by name.
    return conn


def _query(sql: str, params: Tuple = ()) -> List[sqlite3.Row]:
    """Run a SELECT query and return the fetched rows."""
    cur = _get_connection().execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    return rows

###########################################################################
# TOOLS                                                                   #
###########################################################################

def find_financial_metric(keyword: str) -> List[Tuple[int, str]]:
    """Search the financial_metrics table for rows whose *metric_name* contains the
    provided keyword (case-insensitive).

    Parameters
    ----------
    keyword : str
        A case-insensitive substring that should be contained in the metric name.

    Returns
    -------
    List[Tuple[int, str]]
        A list of (metric_id, metric_name) tuples matching the search.
        If nothing matches, the list is empty.
    """
    sql = """
        SELECT metric_id, metric_name
        FROM financial_metrics
        WHERE LOWER(metric_name) LIKE '%' || LOWER(?) || '%'
    """
    rows = _query(sql, (keyword,))
    return [(row["metric_id"], row["metric_name"]) for row in rows]


def get_metric_value_for_year(metric_id: int, year: int) -> Optional[float]:
    """Retrieve the numeric value (in millions) for a given metric and year.

    Parameters
    ----------
    metric_id : int
        The *metric_id* from *financial_metrics*.
    year : int
        The calendar year for which to fetch the value.

    Returns
    -------
    Optional[float]
        The value in millions, or ``None`` if no record exists.
    """
    sql = """
        SELECT value_mm
        FROM financial_values
        WHERE metric_id = ? AND year = ?
    """
    rows = _query(sql, (metric_id, year))
    return rows[0]["value_mm"] if rows else None


def calculate_percentage_change(new_value: float, old_value: float, rounded: bool = True) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Parameters
    ----------
    new_value : float
        The newer value (e.g., 2015).
    old_value : float
        The older value (e.g., 2014).
    rounded : bool, default True
        Whether to round the result to the nearest whole number.

    Returns
    -------
    float
        The percentage change.  If *rounded* is ``True``, the return value is
        rounded with Python's built-in ``round`` which rounds half-to-even.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    change = (new_value - old_value) / old_value * 100
    return round(change) if rounded else change
