import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"

# ------------------------------
# Internal helper (not exported)
# ------------------------------

def _query_scalar(sql: str, params: tuple):
    """Run a SQL query that is expected to return a single scalar value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return row[0]

# ------------------------------
# Public tools the agent can call
# ------------------------------

@lru_cache(maxsize=None)
def get_historical_amortization_millions(year: int) -> float:
    """
   Return the historical amortization expense *in millions of USD* for the given fiscal year.
    Example: get_historical_amortization_millions(2009) -> 7.4
    """
    sql = "SELECT expense_millions FROM historical_amortization WHERE year = ?"
    return float(_query_scalar(sql, (year,)))

@lru_cache(maxsize=None)
def get_forecast_amortization_thousands(year: int) -> int:
    """
   Return the forecasted amortization expense *in thousands of USD* for the specified fiscal year.
    Example: get_forecast_amortization_thousands(2010) -> 5425
    """
    sql = "SELECT expense_thousands FROM forecast_amortization WHERE year = ?"
    return int(_query_scalar(sql, (year,)))

def convert_thousands_to_millions(amount_thousands: int) -> float:
    """
   Utility tool that converts an amount expressed in thousands of USD to millions of USD.
    Example: convert_thousands_to_millions(5425) -> 5.425
    """
    return amount_thousands / 1000.0


def calculate_growth_rate(prev_amount_million: float, next_amount_million: float) -> float:
    """
   Compute the percentage growth rate from prev_amount to next_amount, expressed in percent.
    A negative value indicates a decline. The result is *not* rounded – callers decide on formatting.
    Example: calculate_growth_rate(7.4, 5.425) -> -26.689... (≈ -26.7%)
    """
    if prev_amount_million == 0:
        raise ZeroDivisionError("Previous amount cannot be zero when calculating growth rate")
    return (next_amount_million - prev_amount_million) / prev_amount_million * 100.0