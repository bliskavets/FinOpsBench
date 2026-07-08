import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _query_single_value(query: str, params: tuple) -> Union[float, None]:
    """Internal helper to safely run a parameterised SQL query that must
    return a single row with a single column. If the row is not found it
    returns None. The agent never sees the SQL or the database handle.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


# ---------------------------------------------------------------------------
# Public tools that the agent will be allowed to call
# ---------------------------------------------------------------------------

def fetch_net_assets(plan_name: str, fiscal_year: int) -> float:
    """Return the net assets (in millions) for a specific savings/benefit plan
    in a given fiscal year.

    Parameters
    ----------
    plan_name : str
        The full official name of the benefit or savings plan. For the main
        plan discussed in the scenario use "General Mills Savings Plan".
    fiscal_year : int
        Four-digit fiscal year (e.g., 2007, 2008).

    Returns
    -------
    float
        Net assets expressed in millions of U.S. dollars.
    """
    value = _query_single_value(
        "SELECT net_assets_million FROM plan_assets WHERE plan_name = ? AND fiscal_year = ?;",
        (plan_name, fiscal_year),
    )
    if value is None:
        raise ValueError("No data found for that plan and year.")
    return float(value)


def subtract_numbers(minuend: float, subtrahend: float) -> float:
    """Return the arithmetic difference (minuend − subtrahend) rounded to one
    decimal place. Useful for computing changes between two financial
    figures obtained from other tools.
    """
    return round(minuend - subtrahend, 1)