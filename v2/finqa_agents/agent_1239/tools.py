import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

###############################
# Low-level DB helper (internal)
###############################

def _query_single_value(query: str, params: tuple):
    """Internal helper: execute a query that is expected to return a single numeric value."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic_finance.db database file was not found. Make sure to run the synthetic_db_generator first."
        )
    conn = sqlite3.connect(str(DB_PATH))
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("No value found for the provided parameters: %s" % (params,))
        return float(row[0])
    finally:
        conn.close()

################################
# Public tools available to LLM
################################

def get_index_cumulative_value(index_name: str, date_iso: str) -> float:
    """
    Retrieve the cumulative return value for a given stock market index on a specific date.

    Args:
        index_name: Name of the stock market index (e.g., "s&p 500 index").
        date_iso:  Date in ISO format YYYY-MM-DD (e.g., "2011-10-30").

    Returns:
        The cumulative value (float) of $100 invested on the base date as of *date_iso*.
    """
    query = """
        SELECT cumulative_value
        FROM index_performance
        WHERE lower(index_name) = lower(?) AND date = ?
    """
    return _query_single_value(query, (index_name, date_iso))


def compute_percentage_change(start_value: float, end_value: float) -> float:
    """
    Calculate percentage change between two numeric values.

    Args:
        start_value: The initial value.
        end_value:   The value at the end of the period.

    Returns:
        Percentage change from start_value to end_value, expressed as a float (e.g., 8.1 for 8.1%).
    """
    if start_value == 0:
        raise ZeroDivisionError("Start value cannot be zero when computing percentage change.")
    return (end_value / start_value - 1) * 100.0