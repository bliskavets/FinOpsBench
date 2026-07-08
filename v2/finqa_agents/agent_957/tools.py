import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


def _query_metric(company: str, year: int, metric: str) -> Optional[float]:
    """Internal helper – returns the amount (in millions) for the requested metric.

    Parameters
    ----------
    company : str
        Company name as stored in the DB (case-insensitive match is used).
    year : int
        Fiscal year to query.
    metric : str
        Metric name (e.g. "Net Income", "Net Revenue").

    Returns
    -------
    Optional[float]
        Amount in millions or None if not found.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = lambda cursor, row: row[0]
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM income_statement
        WHERE lower(company) = lower(?) AND fiscal_year = ? AND lower(metric) = lower(?)
        """,
        (company, year, metric),
    )
    result = cur.fetchone()
    conn.close()
    return result


# ------------------------ PUBLIC TOOLS ------------------------ #

def get_financial_metric_amount(company: str, year: int, metric: str) -> float:
    """Return the amount (in millions USD) for a given metric and fiscal year.

    Example usage:  
        amount = get_financial_metric_amount("Entergy New Orleans", 2003, "Net Income")
    """
    amount = _query_metric(company, year, metric)
    if amount is None:
        raise ValueError(
            f"Metric '{metric}' for company '{company}' in {year} not found in the database."\
        )
    return amount


def calculate_percentage(numerator: float, denominator: float, precision: int = 2) -> str:
    """Return a string with the percentage value formatted to the desired precision.

    This is a convenience tool so that an agent can offload the arithmetic.
    The function will raise ZeroDivisionError if denominator is 0.

    Parameters
    ----------
    numerator : float
        The part value.
    denominator : float
        The whole value.
    precision : int, optional
        How many digits after the decimal point to keep. Default is 2.

    Returns
    -------
    str
        Percentage formatted like "3.79%".
    """
    percentage_value = (numerator / denominator) * 100
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(percentage_value)
