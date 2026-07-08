import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# -----------------------------
# Helper (internal use only)
# -----------------------------

def _fetch_single_value(query: str, params: tuple) -> Union[float, int]:
    """Utility wrapper that executes a scalar SELECT and returns the first column.

    This helper opens a short-lived connection for every call so that the tool
    functions remain stateless (easier to sandbox in an LLM execution setting).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned from database for params %s" % (params,))
    return row[0]

# ---------------------------------------------------------------------------
# Exposed tools – ONLY those required to answer the target question.
# Each tool is deliberately narrow so that an agent must combine them in at
# least two hops to arrive at the final solution.
# ---------------------------------------------------------------------------

def get_stock_based_compensation(year: int) -> float:
    """Return the gross stock-based compensation expense (before tax) for a given year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2015).

    Returns
    -------
    float
        Total stock-based compensation (USD millions) for the specified year.
    """
    query = (
        "SELECT gross_compensation FROM stock_compensation_summary WHERE year = ?"
    )
    return float(_fetch_single_value(query, (year,)))


def get_income_tax_benefit(year: int) -> float:
    """Return the income-tax benefit associated with stock compensation for a given year.

    The value may be negative in the disclosure; this function preserves the
    sign so that callers can decide whether to take an absolute value.
    """
    query = (
        "SELECT income_tax_benefit FROM stock_compensation_summary WHERE year = ?"
    )
    return float(_fetch_single_value(query, (year,)))


def compute_rate(numerator: float, denominator: float, as_percentage: bool = True) -> float:
    """Compute a simple ratio (numerator / denominator).

    When *as_percentage* is True, the function returns the ratio multiplied by
    100 so that a value like 0.364 is returned as 36.4 (matching percentage-style
    answers).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero to compute a rate.")
    ratio = numerator / denominator
    return ratio * 100.0 if as_percentage else ratio


__all__ = [
    "get_stock_based_compensation",
    "get_income_tax_benefit",
    "compute_rate",
]