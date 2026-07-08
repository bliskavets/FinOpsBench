import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple = ()) -> Union[float, None]:
    """Helper that opens a short-lived connection, executes the query and
    returns the first column of the first row (or None)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# --------------------------- TOOLS EXPOSED TO THE AGENT ---------------------------

def get_segment_revenue(segment: str, year: int) -> float:
    """Return the revenue (in millions) for a given business segment and fiscal year.

    Parameters
    ----------
    segment : str
        Name of the business segment (e.g. "gfs", "ifs"). The lookup is case-insensitive.
    year : int
        Fiscal year (e.g. 2016).

    Returns
    -------
    float
        Revenue amount in millions. If the entry does not exist, returns 0.0.
    """
    amount = _fetch_single_value(
        """
        SELECT amount
        FROM segment_revenues
        WHERE lower(segment) = lower(?) AND year = ?
        """,
        (segment, year),
    )
    return float(amount) if amount is not None else 0.0


def calculate_percentage(part: float, whole: float, rounding: int = 0) -> str:
    """Return `part` expressed as a percentage of `whole`.

    Parameters
    ----------
    part : float
        Numerator value.
    whole : float
        Denominator value.
    rounding : int, default 0
        Number of decimal places to round to. Default 0 means nearest whole number.

    Returns
    -------
    str
        Percentage string like "46%".
    """
    if whole == 0:
        return "0%"
    pct = (part / whole) * 100
    fmt = f"{{:.{rounding}f}}%" if rounding > 0 else "{:.0f}%"
    return fmt.format(round(pct, rounding))