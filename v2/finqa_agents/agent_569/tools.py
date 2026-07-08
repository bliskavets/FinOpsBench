import sqlite3
from pathlib import Path
from typing import Dict

# -----------------------------------------------------------------------------
# Tool Layer for the Synthetic Finance Environment (minimal version)
# -----------------------------------------------------------------------------
# The agent is NOT allowed to run arbitrary SQL.  Instead we expose a handful of
# task-oriented helper functions that sit on top of the SQLite database created
# by `synthetic_db_generator.py`.
# -----------------------------------------------------------------------------

# Default location of the database.  Can be overridden by setting
# TOOLS_DB_PATH before importing the module (useful for tests).
DB_PATH: Path = Path(__file__).parent / "synthetic_finance.db"


def _open_connection():
    """Internal helper that opens a read-only SQLite connection."""
    # `uri=True` lets us open the file in read-only mode which is a bit safer.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# -----------------------------------------------------------------------------
# Public tools
# -----------------------------------------------------------------------------

def get_metric_value(metric_name: str, year: int) -> float:
    """Return the numeric value (as float) for the requested metric and year.

    Parameters
    ----------
    metric_name : str
        The name of the financial metric, e.g. "debt_to_capital".
    year : int
        The fiscal year of interest (e.g. 2008, 2009).

    Returns
    -------
    float
        The value as stored in the database.  For percentage figures the value
        is given in *percentage points* (57.3 means 57.3%).
    """

    query = """
        SELECT value
        FROM   capital_ratios
        WHERE  metric = ? AND year = ?
    """

    with _open_connection() as conn:
        cur = conn.execute(query, (metric_name, year))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for metric '{metric_name}' in year {year}")
        return float(row[0])


def fetch_metric_series(metric_name: str) -> Dict[int, float]:
    """Return a {year: value} mapping for all years available for a metric."""
    query = "SELECT year, value FROM capital_ratios WHERE metric = ?"
    with _open_connection() as conn:
        cur = conn.execute(query, (metric_name,))
        return {int(year): float(val) for year, val in cur.fetchall()}


def calculate_difference(old_value: float, new_value: float) -> float:
    """Compute the change in percentage points between two values.

    The function implements:  Δ = new_value − old_value.
    """
    return new_value - old_value


def format_as_signed_one_decimal(value: float) -> str:
    """Return the value formatted with one decimal place, keeping the sign."""
    # Explicit "+" for negative is not needed; default `-` appears automatically.
    # But we want the string to start with a minus if negative, nothing otherwise.
    return f"{value:+.1f}" if value < 0 else f"{value:.1f}"


__all__ = [
    "get_metric_value",
    "fetch_metric_series",
    "calculate_difference",
    "format_as_signed_one_decimal",
]