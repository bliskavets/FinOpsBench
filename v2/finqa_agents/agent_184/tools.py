import os
import sqlite3
from typing import Optional

# Default path to the SQLite database created by `synthetic_db_generator.py`.
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _query_cash_flow(year: int, metric: str) -> Optional[float]:
    """Internal helper that fetches a single numeric value for a given (year, metric)
    combination from the cash_flow table. Returns None if the record doesn't exist.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value FROM cash_flow
        WHERE year = ? AND metric = ?
        """,
        (year, metric),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


# ----------------------------- PUBLIC TOOLS ----------------------------- #

def get_cash_provided_by_operations_adjusted(year: int) -> float:
    """Return the adjusted cash provided by operating activities for a given year.

    Parameters
    ----------
    year : int
        The fiscal year to query.

    Returns
    -------
    float
        Cash provided by operating activities adjusted for the receivables
        securitization facility (in millions USD).
    """
    return _query_cash_flow(year, "cash_provided_by_ops_adj")


def get_receivables_securitization_amount(year: int) -> float:
    """Return the receivables securitization facility amount for a given year.

    Parameters
    ----------
    year : int
        The fiscal year to query.

    Returns
    -------
    float
        Receivables securitization facility amount (in millions USD).
    """
    return _query_cash_flow(year, "receivables_securitization_facility")


def compute_percentage(part: float, whole: float, decimals: int = 1) -> float:
    """Compute a percentage with configurable rounding.

    Parameters
    ----------
    part : float
        The numerator in the percentage calculation.
    whole : float
        The denominator in the percentage calculation.
    decimals : int, optional
        The number of decimal places to round the result to (default is 1).

    Returns
    -------
    float
        The computed percentage, rounded to the specified precision.
    """
    if whole == 0:
        raise ValueError("Cannot compute percentage: denominator is zero.")
    percentage = (part / whole) * 100
    return round(percentage, decimals)
