import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # all tools assume the database was generated at this location


def _query_cash_flow(metric: str, months: int, period_end: str) -> int:
    """Internal helper that fetches a cash-flow value (in thousands of USD) from the synthetic database.

    Parameters
    ----------
    metric : str
        The metric name stored in the `cash_flows.metric` column.
    months : int
        Length of the measurement period (3, 12, etc.).
    period_end : str
        End date of the period in ISO format (YYYY-MM-DD).

    Returns
    -------
    int
        Cash-flow value as signed integer (in thousands of USD).
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM cash_flows
            WHERE metric = ? AND months = ? AND period_end = ?
            """,
            (metric, months, period_end),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No entry found for metric={metric}, months={months}, period_end={period_end}"
            )
        return int(row[0])


# ---------------------------------------------------------------------------
# Public tools that an agent can invoke
# ---------------------------------------------------------------------------

def get_adjusted_consolidated_cash_flow(period_end: str = "2006-12-31", months: int = 12) -> int:
    """Return adjusted consolidated cash flow (in thousands USD) for a given period.

    Useful for obtaining the \"whole\" amount against which specific components (such as
    non-tower cash flow) can be compared.
    """
    return _query_cash_flow("adjusted_consolidated", months, period_end)


def get_non_tower_cash_flow(period_end: str = "2006-12-31", months: int = 12) -> int:
    """Return non-tower cash flow (in thousands USD) for a given period.

    This represents the portion of cash flow that is not related to tower operations.
    """
    return _query_cash_flow("non_tower", months, period_end)


def calculate_percentage(part: Union[int, float], whole: Union[int, float], decimal_places: int = 1) -> str:
    """Return *part* as a percentage of *whole* formatted with the requested precision.

    Example: if part = -22_614 and whole = 607_928 the function returns "-3.7%".
    """
    if whole == 0:
        raise ZeroDivisionError("The 'whole' value cannot be zero when computing a percentage.")
    pct = part / whole * 100
    fmt = f"{{pct:.{decimal_places}f}}%"
    return fmt.format(pct=pct)
