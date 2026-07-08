import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

###############################
# Helper for internal use only
###############################

def _fetch_one(query: str, params: tuple):
    """Tiny helper to run a parametrised SELECT that must return exactly one row/column."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows: " + query)
        return row[0]

###############################
# Public tool functions
###############################

def get_capital_gain_distribution_amount(year: int) -> float:
    """
    Retrieve the dollar amount (in millions) of the line item
    "capital gain distributions received" for a given fiscal year.
    Example usage (pseudocode inside the agent):
        amt_2007 = call_tool("get_capital_gain_distribution_amount", {"year": 2007})
    """
    query = "SELECT amount FROM capital_gain_distributions WHERE year = ?"
    return _fetch_one(query, (year,))


def get_metric_dollar_change(metric: str, year_from: int, year_to: int) -> float:
    """
    Return the dollar change for *metric* from *year_from* to *year_to* as it is
    stored in the report table.  The sign of the returned value indicates the
    direction of the change (positive = increase, negative = decrease).
    The metric names follow snake_case, e.g. "capital_gain_distributions_received".
    """
    query = (
        "SELECT dollar_change FROM metric_changes "
        "WHERE metric = ? AND year_from = ? AND year_to = ?"
    )
    return _fetch_one(query, (metric, year_from, year_to))


def get_metric_change_half_percent(metric: str, year_from: int, year_to: int) -> float:
    """
    Return the numeric value that is shown in parentheses in the report's
    "change" column for the given *metric* (between *year_from* and *year_to*).
    This figure represents **half** of the absolute percentage change.
    For example, for the change in capital-gain distributions received from
    2007 to 2008 the report shows "(16.5)", and this tool will therefore
    return 16.5 (always positive).
    """
    query = (
        "SELECT percent_change_half FROM metric_changes "
        "WHERE metric = ? AND year_from = ? AND year_to = ?"
    )
    return _fetch_one(query, (metric, year_from, year_to))
