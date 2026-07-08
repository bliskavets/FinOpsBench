import sqlite3
from typing import List, Dict, Any

# All tools assume the SQLite file has the default name that the generator uses.
DB_PATH = "synthetic_finance.db"

def _run_query(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to execute a read-only query against the synthetic DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools that the agent can use
# ---------------------------------------------------------------------------

def list_all_investments() -> List[str]:
    """Return a list with the names of all investment options available in the database."""
    rows = _run_query("SELECT DISTINCT investment_name FROM investment_values ORDER BY investment_name;")
    return [r[0] for r in rows]


def get_investment_value(investment_name: str, date: str) -> float:
    """Return the numerical value for a given investment on a specific date.

    Parameters
    ----------
    investment_name : str
        The exact name of the investment (e.g. "hum", "s&p 500", "peer group").
    date : str
        The date in ISO format YYYY-MM-DD (e.g. "2010-12-31").
    """
    rows = _run_query(
        """
        SELECT value FROM investment_values
        WHERE investment_name = ? AND date = ?;
        """,
        (investment_name, date),
    )
    if not rows:
        raise ValueError(f"No value found for {investment_name} on {date}")
    return rows[0][0]


def calculate_percentage_return(start_value: float, end_value: float) -> float:
    """Compute the percentage return between two numeric values.

    The result is the arithmetic percentage change, *not* formatted with a percent sign.
    Example: start_value=100, end_value=162 -> returns 62.0
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero to compute return")
    return (end_value - start_value) / start_value * 100.0
