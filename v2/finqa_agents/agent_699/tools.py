import sqlite3
from typing import Optional
from pathlib import Path

# -----------------------------
# Configuration
# -----------------------------
# The SQL database will be created by `synthetic_db_generator.py` and, by default,
# lives in the current working directory under the following name.  You may
# change this value if you relocate the database, or you can pass an explicit
# path to each tool via the optional ``db_path`` argument.
DEFAULT_DB_PATH = Path("synthetic_finance.db")

# -----------------------------
# Internal helpers (not exposed as tools)
# -----------------------------

def _fetch_single_value(query: str, params: tuple, db_path: Path) -> Optional[float]:
    """Run *scalar* SQL query and return the first column of the first row or ``None``."""
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row is not None else None

# -----------------------------
# Tool definitions (EXPORTED)
# -----------------------------

def get_metric_value(metric_name: str, year: int, db_path: Path = DEFAULT_DB_PATH) -> float:
    """
    Retrieve the numeric value (in millions) of a given financial metric for a
    specific fiscal year.

    Parameters
    ----------
    metric_name : str
        The name of the metric to look up (e.g. "rental_expense_net").
    year : int
        Four-digit fiscal year (e.g. 2005).
    db_path : Path, optional
        Path to the SQLite database.  Defaults to the standard synthetic DB.

    Returns
    -------
    float
        The metric's value expressed in *millions* of the reporting currency.
    """
    value = _fetch_single_value(
        """
        SELECT value_million
        FROM financial_metrics
        WHERE metric_name = ? AND year = ?
        """,
        (metric_name, year),
        db_path,
    )
    if value is None:
        raise ValueError(
            f"Metric '{metric_name}' for year {year} not found in database '{db_path}'."
        )
    return float(value)


def list_available_years(metric_name: str, db_path: Path = DEFAULT_DB_PATH) -> list:
    """
    Return a sorted list of all years for which a given metric is stored.
    This helper can be used by an agent to discover what years are available
    before querying specific values.
    """
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute(
        """
        SELECT year
        FROM financial_metrics
        WHERE metric_name = ?
        ORDER BY year
        """,
        (metric_name,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years
