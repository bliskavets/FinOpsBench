import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default path used by the generator.

# ---------------------------------------------------------------------------
# Helper that every tool uses to retrieve the single (numeric) metric value
# for a given metric name and ISO date (YYYY-MM-DD).
# ---------------------------------------------------------------------------

def _query_metric(metric_name: str, metric_date: str) -> Union[float, None]:
    """Return the metric_value for the (metric_name, metric_date) pair.

    If the pair does not exist in the database, the function returns None.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT metric_value
        FROM balance_sheet_metrics
        WHERE metric_name = ? AND metric_date = ?
        LIMIT 1
        """,
        (metric_name, metric_date),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# Public tool functions – these are the API that the agent will see.
# ---------------------------------------------------------------------------

def get_tangible_book_value(metric_date: str) -> float:
    """Retrieve the tangible book value (in billions of USD) for a given date.

    Example:
        >>> get_tangible_book_value("2009-12-31")  # returns 2.2
    """
    value = _query_metric("tangible_book_value", metric_date)
    if value is None:
        raise ValueError(f"Tangible book value for {metric_date} not found in DB.")
    return value


def get_cash_and_investment_total(metric_date: str) -> float:
    """Return the combined cash & cash equivalents plus mutual fund investments (in billions USD) for the date.

    Example:
        >>> get_cash_and_investment_total("2009-12-31")  # returns 1.4
    """
    value = _query_metric(
        "cash_and_cash_equivalents_and_mutual_fund_investments", metric_date
    )
    if value is None:
        raise ValueError(
            f"Cash + investment total for {metric_date} not found in DB."
        )
    return value


def calculate_percentage(part: float, whole: float) -> int:
    """Compute the rounded whole-number percentage that 'part' is of 'whole'.

    The computation follows the standard formula:  round((part / whole) * 100)
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with whole == 0.")
    return round((part / whole) * 100)


__all__ = [
    "get_tangible_book_value",
    "get_cash_and_investment_total",
    "calculate_percentage",
]