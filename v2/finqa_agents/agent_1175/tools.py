import sqlite3
from typing import List, Dict

_DB_PATH = "synthetic_finance.db"

# ------------- Low-level helpers (not exposed) -------------

def _query_db(query: str, params: tuple = ()) -> List[tuple]:
    """Execute a read-only query against the SQLite database and return rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ------------- Public Tools -------------

def list_years_with_metric(segment: str, metric: str) -> List[int]:
    """
    Return a list of fiscal years for which *segment* has data recorded for a
    particular *metric*.

    Example:
        years = list_years_with_metric("Electronic Systems", "operating_profit")
    """
    rows = _query_db(
        """
        SELECT DISTINCT year FROM segment_financials
        WHERE segment = ? AND metric = ?
        ORDER BY year
        """,
        (segment, metric),
    )
    return [int(r[0]) for r in rows]


def get_metric_value(segment: str, metric: str, year: int) -> float:
    """
    Fetch the value for *metric* (e.g., "operating_profit") for a given
    *segment* and *year*.

    The value is returned in millions (same unit as stored in the DB).
    """
    rows = _query_db(
        """
        SELECT value FROM segment_financials
        WHERE segment = ? AND metric = ? AND year = ?
        LIMIT 1
        """,
        (segment, metric, year),
    )
    if not rows:
        raise ValueError(
            f"No entry found for segment '{segment}', metric '{metric}', year {year}."
        )
    return float(rows[0][0])


def compute_average(values: List[float]) -> float:
    """
    Compute the arithmetic mean of a list of numeric *values*.
    """
    if not values:
        raise ValueError("compute_average() received an empty list")
    return sum(values) / len(values)
