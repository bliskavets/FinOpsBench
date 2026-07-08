import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path("synthetic_finance.db")

# -----------------------------------------------------------------------------
# Low-level helper (kept private – not exposed as a tool to the agent)
# -----------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper that runs a query and returns the first column of the
    first row (or ``None`` if the query returns no rows). This function is
    intentionally **not** exposed to the agent so that direct SQL access is
    impossible from the outside world.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]

# -----------------------------------------------------------------------------
# Public tools (visible for the agent)
# -----------------------------------------------------------------------------


def get_average_spot_rate(year: int) -> float:
    """Return the *average* spot rate (in R$/MWh) for a given calendar year.

    Parameters
    ----------
    year : int
        Calendar year for which the average spot rate is requested.

    Returns
    -------
    float
        The average spot rate for the specified year. If the rate is missing
        in the dataset, the function returns ``None``.
    """
    query = "SELECT average_spot_rate FROM spot_prices WHERE year = ?;"
    return _fetch_single_value(query, (year,))


def calculate_percentage_change(start_value: float, end_value: float) -> str:
    """Calculate the percentage change from *start_value* to *end_value*.

    The result is rounded to the nearest integer and returned as a string with
    the percent sign (e.g. "-67%" or "15%").

    Parameters
    ----------
    start_value : float
        The initial value (denominator of the change calculation).
    end_value : float
        The final value (numerator of the change calculation).

    Returns
    -------
    str
        Rounded percentage change expressed with the percent sign.
    """
    if start_value is None or end_value is None:
        raise ValueError("Both start_value and end_value must be provided.")

    change = (end_value - start_value) / start_value * 100
    rounded = int(round(change))
    return f"{rounded}%"