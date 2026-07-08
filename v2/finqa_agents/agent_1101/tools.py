import sqlite3
from functools import lru_cache
from typing import Union

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _get_connection():
    """Return a cached connection to the synthetic finance database."""
    return sqlite3.connect(DB_PATH)


def _get_metric(year: int, column: str) -> Union[float, None]:
    """Fetch a single numeric metric from the equity_method_summaries table.

    Parameters
    ----------
    year : int
        The fiscal year of interest.
    column : str
        The column / metric name (e.g., "revenues").

    Returns
    -------
    float | None
        The requested value or None if the record does not exist.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        f"""SELECT {column} FROM equity_method_summaries WHERE year = ?""", (year,)
    )
    row = cur.fetchone()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Publicly exposed tools (imported by the agent)
# ---------------------------------------------------------------------------

def get_revenues_for_year(year: int) -> float:
    """Return total revenues (in millions USD) for equity-method investments for a given year."""
    value = _get_metric(year, "revenues")
    if value is None:
        raise ValueError(f"No data for year {year}")
    return value


def get_stockholders_equity_for_year(year: int) -> float:
    """Return stockholders' equity (in millions USD) for equity-method investments for a given year."""
    value = _get_metric(year, "stockholders_equity")
    if value is None:
        raise ValueError(f"No data for year {year}")
    return value


def list_available_years() -> list:
    """Return a list of fiscal years for which financial data are available. (Utility/distraction tool)"""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT year FROM equity_method_summaries ORDER BY year")
    return [row[0] for row in cur.fetchall()]
