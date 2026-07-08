import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

############################################################
# Helper (internal)                                        #
############################################################

def _fetch_single_value(year: int, metric: str) -> float:
    """Internal helper that fetches a single numeric value from the DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM financials
        WHERE year = ? AND metric = ?
        """,
        (year, metric.lower()),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No record found for metric '{metric}' in {year}.")
    return float(row[0])

############################################################
# Public tools                                             #
############################################################

def get_financial_metric_value(year: int, metric_name: str) -> float:
    """Return the numeric value (as float) of a financial metric for the specified year.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g., 2014).
    metric_name : str
        Name of the financial metric (e.g., "operating_income", "revenue").

    Returns
    -------
    float
        The metric value.
    """
    return _fetch_single_value(year, metric_name)


def list_years_with_metric(metric_name: str) -> List[int]:
    """Return a sorted list of years for which the specified metric is present.

    This tool can be useful to discover the available historical data
    before fetching individual values.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT year FROM financials WHERE metric = ? ORDER BY year;
        """,
        (metric_name.lower(),),
    )
    years = [int(row[0]) for row in cur.fetchall()]
    conn.close()
    return years


def calculate_percentage_change(new_value: float, old_value: float, decimal_places: int = 1) -> str:
    """Return the percentage change from `old_value` to `new_value` formatted as a string.

    The function computes: ((new - old) / old) * 100 and formats the
    result with the requested number of decimal places, followed by a % sign.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when computing percentage change.")
    change = (new_value - old_value) / old_value * 100
    format_string = f"{{:.{decimal_places}f}}%"
    return format_string.format(change)
