import sqlite3
from typing import Optional

# Path to the sqlite database that synthetic_db_generator.py creates.
DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Helper (internal) function – NOT exposed as a tool.
# -----------------------------------------------------------------------------

def _fetch_metric(metric_name: str, as_of_date: Optional[str] = None) -> float:
    """Internal helper that retrieves a single metric value from the database.

    Args:
        metric_name: Descriptive name of the metric to locate.
        as_of_date:  Optional ISO date string (YYYY-MM-DD). If provided, the row
            must also match this date. If None, the most recent row for the
            metric is returned.

    Returns:
        The numeric value stored in the database (float).

    Raises:
        ValueError: If the metric is not found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    if as_of_date is None:
        cur.execute(
            """
            SELECT value FROM pension_metrics
            WHERE metric_name = ?
            ORDER BY as_of_date DESC
            LIMIT 1;
            """,
            (metric_name,),
        )
    else:
        cur.execute(
            """
            SELECT value FROM pension_metrics
            WHERE metric_name = ? AND as_of_date = ?
            LIMIT 1;
            """,
            (metric_name, as_of_date),
        )

    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(
            f"Metric '{metric_name}'{' on ' + as_of_date if as_of_date else ''} not found in DB."
        )
    return float(row[0])

# -----------------------------------------------------------------------------
# PUBLIC TOOLS – meant to be used by an autonomous agent.
# -----------------------------------------------------------------------------

def get_unrecognized_prior_service_cost(date: str) -> float:
    """Return the unrecognized prior service cost (in thousands) for the given date.

    Args:
        date: ISO formatted date string (YYYY-MM-DD) to identify the record.

    Returns:
        Numeric amount (float) representing the unrecognized prior service cost
        in thousands of dollars.
    """
    return _fetch_metric("unrecognized prior service cost", date)


def get_prepaid_pension_cost(date: str) -> float:
    """Return the prepaid pension cost (in thousands) for the given date.

    Args:
        date: ISO formatted date string (YYYY-MM-DD) to identify the record.

    Returns:
        Numeric amount (float) representing the prepaid pension cost in
        thousands of dollars.
    """
    return _fetch_metric("prepaid pension cost", date)


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Calculate a percentage with a fixed number of decimal places.

    Given two numeric inputs, compute (numerator / denominator) * 100 and return
    the formatted string with the requested number of decimal places followed by
    a percent sign.

    Args:
        numerator:   The value on the top of the fraction.
        denominator: The value on the bottom of the fraction.
        decimals:    Number of digits after the decimal point (default = 1).

    Returns:
        String representing the percentage, e.g. "37.8%".

    Raises:
        ZeroDivisionError: If denominator is zero.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")

    factor = 10 ** decimals
    pct_value = round((numerator / denominator) * 100 * factor) / factor
    format_str = f"{{:.{decimals}f}}%"
    return format_str.format(pct_value)
