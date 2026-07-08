import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # all tools connect to this local sqlite file

############################################################
# Tool 1: low-level data access (abstracted)
############################################################

def get_net_sales(year: int) -> float:
    """Return the net sales (in millions USD) for the given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2012, 2013, 2014)

    Returns
    -------
    float
        Net sales value stored in the database for that year.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT net_sales FROM financials WHERE year = ?", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Year {year} not found in financials table")
    return float(row[0])

############################################################
# Tool 2: arithmetic helpers — encourage multi-hop reasoning
############################################################

def diff(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Return the arithmetic difference: new_value − old_value."""
    return float(new_value) - float(old_value)


def percent(part: Union[int, float], whole: Union[int, float]) -> float:
    """Return `part / whole * 100` (percentage).

    The caller is responsible for supplying part and whole in matching units.
    """
    return float(part) / float(whole) * 100.0

############################################################
# Tool 3: convenience wrapper (one-hop alternative)
############################################################

def net_sales_percent_change(start_year: int, end_year: int, decimal_places: int = 1) -> str:
    """Return formatted percent change in net sales from `start_year` to `end_year`.

    This is a thin wrapper that internally uses the other tools, so an agent
    can either call this directly (one hop) or perform the calculation in
    multiple hops using the lower-level tools above.
    """
    old_val = get_net_sales(start_year)
    new_val = get_net_sales(end_year)
    change = diff(new_val, old_val)
    pct = percent(change, old_val)
    fmt = f"{pct:.{decimal_places}f}%"
    return fmt
