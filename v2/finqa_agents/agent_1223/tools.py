import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Tool 1: Data Access (abstracted)
# ---------------------------------------------------------------------------

def get_hqla_excess_net_outflows_value(year: int, db_path: Optional[str] = None) -> float:
    """
    Retrieve the "HQLa in excess of net outflows" figure for the requested year
    (e.g., 2016, 2017) from the synthetic finance database.  The value is
    expressed in billions of dollars.

    Parameters
    ----------
    year : int
        Calendar year of interest (e.g. 2017).
    db_path : str, optional
        Path to the SQLite database file.  If omitted, the default
        synthetic_finance.db file in the current working directory is used.

    Returns
    -------
    float
        The metric value for the given year, in billions of dollars.
    """
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value_billion
        FROM liquidity_metrics
        WHERE year = ? AND metric_name = 'hqla_excess_net_outflows'
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No HQLa-excess-net-outflows entry found for year {year} in DB {path}.")
    return float(row[0])


# ---------------------------------------------------------------------------
# Tool 2: Numeric helper
# ---------------------------------------------------------------------------

def calculate_percentage_change(new_value: float, old_value: float, decimals: int = 1) -> float:
    """
    Calculate the percentage change from `old_value` to `new_value`.

    The result is rounded to the number of decimal places specified by
    `decimals` (default is one decimal, e.g. 15.1).

    Returns
    -------
    float
        Percentage change, with sign preserved (positive for an increase,
        negative for a decrease).
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of zero.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, decimals)


# ---------------------------------------------------------------------------
# Tool 3: Presentation helper
# ---------------------------------------------------------------------------

def format_as_percentage_string(value: float, decimals: int = 1) -> str:
    """
    Convert a numeric percentage into a human-readable string with a trailing
    percent sign.  E.g., 15.1 -> "15.1%".
    """
    formatted = f"{round(value, decimals):.{decimals}f}%" if decimals > 0 else f"{round(value)}%"
    return formatted
