import sqlite3
import os
from typing import List, Tuple

DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

############################
# Low-level helper (private)
############################

def _fetch_metric(metric_name: str, year: int) -> float:
    """Internal helper that pulls a metric value for a given year from the
    SQLite database.  Raises ValueError if no row is found.
    """
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"SQLite database not found at '{DB_PATH}'. Run the DB generator first."
        )

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value_millions FROM financial_metrics
            WHERE metric_name = ? AND year = ?
            """,
            (metric_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Metric '{metric_name}' for year {year} not found in database."
            )
        return float(row[0])

########################################
# Public tools available to the agent  #
########################################

def get_non_operating_income_expense_gaap(year: int) -> float:
    """Return BlackRock's non-operating income (expense) GAAP basis, in millions
    of dollars, for the specified fiscal *year* (e.g. 2010).
    """
    metric = "non_operating_income_expense_gaap"
    return _fetch_metric(metric, year)


def list_years_available_for_metric(metric_name: str) -> List[int]:
    """Return all fiscal years for which *metric_name* is stored in the database.
    This can help an agent discover valid years before fetching individual values.
    """
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"SQLite database not found at '{DB_PATH}'. Run the DB generator first."
        )
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT year FROM financial_metrics WHERE metric_name = ? ORDER BY year",
            (metric_name,),
        )
        rows = cur.fetchall()
    return [int(r[0]) for r in rows]


def compute_percent_change(old_value: float, new_value: float) -> float:
    """Compute the percent change from *old_value* to *new_value*.

    The formula used is: ((new - old) / |old|) * 100
    The absolute value of the denominator avoids ambiguity when *old_value* is negative.
    The function returns the raw (non-rounded) percentage, which might be a float
    like 482.999...  Rounding, if desired, should be handled by the caller.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percent change when old value is zero.")
    return (new_value - old_value) / abs(old_value) * 100.0
