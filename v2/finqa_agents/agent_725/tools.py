import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _query_database(query: str, params: tuple):
    """Utility function to run a read-only query against the SQLite db and return all rows."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Synthetic finance database not found. Have you run synthetic_db_generator.py?"  # noqa: E501
        )
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def get_available_years_for_metric(metric: str) -> List[int]:
    """
    Return a list of all years for which the given financial `metric` is present
    in the synthetic finance database.

    Example usage:
        >>> get_available_years_for_metric("cash_flow")
        [2011, 2012, 2013]
    """
    rows = _query_database(
        "SELECT DISTINCT year FROM financial_metrics WHERE metric = ? ORDER BY year ASC;",
        (metric,),
    )
    return [row[0] for row in rows]


def get_metric_amount(metric: str, year: int) -> float:
    """
    Retrieve the value (in millions) for the specified `metric` and `year`.

    If the combination is not found, an informative ValueError is raised.
    """
    rows = _query_database(
        "SELECT amount_millions FROM financial_metrics WHERE metric = ? AND year = ?;",
        (metric, year),
    )
    if not rows:
        raise ValueError(f"No entry found for metric '{metric}' in year {year}.")
    # There should be exactly one row; take the first element.
    return rows[0][0]


def compute_arithmetic_mean(numbers: List[float]) -> float:
    """
    Compute the arithmetic mean of a list of numeric values.

    The caller must provide a non-empty list. The result is returned as a
    floating-point number.
    """
    if not numbers:
        raise ValueError("compute_arithmetic_mean received an empty list.")
    return sum(numbers) / len(numbers)
