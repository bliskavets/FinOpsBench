import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"  # the database file is created by synthetic_db_generator.py

# -----------------------------------------------------------------------------
# Helper – internal use only
# -----------------------------------------------------------------------------

def _get_connection():
    """Return a read-only connection to the synthetic finance database."""
    # uri syntax opens the db in read-only mode; this prevents the agent from
    # accidentally mutating the data.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)

# -----------------------------------------------------------------------------
# Public tools – every function below will be exposed to the agent
# -----------------------------------------------------------------------------

def search_financial_metrics(keyword: str) -> List[str]:
    """
    Search for all financial metrics whose name contains the given keyword
    (case-insensitive).

    Parameters
    ----------
    keyword : str
        A substring to look for inside metric names. For example
        "net earnings".

    Returns
    -------
    List[str]
        A list of distinct metric names that match the search criterion. The
        list may be empty if nothing matches.
    """
    kw = f"%{keyword.lower()}%"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT metric_name
            FROM financial_metrics
            WHERE LOWER(metric_name) LIKE ?
            ORDER BY metric_name
            """,
            (kw,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_financial_metric_value(metric_name: str, fiscal_year: int) -> float:
    """
    Retrieve the numeric value (in millions) for the specified financial metric
    and fiscal year.

    This tool is case-insensitive with respect to `metric_name`.

    Parameters
    ----------
    metric_name : str
        Exact metric name to look up. You can obtain valid names via
        `search_financial_metrics`.
    fiscal_year : int
        The fiscal year of interest (e.g. 2018).

    Returns
    -------
    float
        The metric value as stored in the database (positive or negative).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value_millions
            FROM financial_metrics
            WHERE LOWER(metric_name) = LOWER(?) AND fiscal_year = ?
            LIMIT 1
            """,
            (metric_name, fiscal_year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No value found for metric '{metric_name}' in fiscal year {fiscal_year}."
        )
    return float(row[0])


def calculate_percentage_change(previous_value: float, new_value: float) -> float:
    """
    Calculate the percentage change from `previous_value` to `new_value`.

    The classical formula is used:
        ((new_value - previous_value) / previous_value) * 100

    Parameters
    ----------
    previous_value : float
        The starting value (denominator).
    new_value : float
        The ending value (numerator difference).

    Returns
    -------
    float
        Percentage change expressed as a positive or negative float. For
        example, 12.5 represents a +12.5% change.
    """
    if previous_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change when previous value is 0")
    return (new_value - previous_value) / previous_value * 100
