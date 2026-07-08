import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Utility – internal helper to open the single sqlite db used in this stage.
# ---------------------------------------------------------------------------

def _get_connection(path: str = DB_PATH):
    """Return a sqlite3 connection to the synthetic finance database."""
    return sqlite3.connect(path)

# ---------------------------------------------------------------------------
# TOOLS EXPOSED TO THE AGENT -------------------------------------------------
# ---------------------------------------------------------------------------


def get_excluded_restricted_shares(year: int, db_path: str = DB_PATH) -> Optional[float]:
    """
    Return the number (in millions) of restricted shares that were excluded
    from the diluted-EPS calculation for the given fiscal *year*.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2016).
    db_path : str, optional
        Path to the sqlite database. Defaults to the canonical
        ``synthetic_finance.db`` produced by *synthetic_db_generator.py*.

    Returns
    -------
    float or None
        The number of excluded restricted shares (millions). If the year does
        not exist in the database the function returns *None*.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT shares_million FROM excluded_restricted_shares WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


def compute_absolute_difference(value_a: float, value_b: float) -> float:
    """
    Given two numeric values return the absolute difference between them,
    rounded to one decimal place. This is a generic arithmetic helper that
    can be reused for other tasks as well.
    """
    if value_a is None or value_b is None:
        raise ValueError("Both input values must be provided and non-None.")
    return round(abs(value_a - value_b), 1)


# Optional helper that might entice the agent to explore but is NOT needed to
# solve the task. It lists all years present. This adds a tiny bit of
# distraction/complexity to the environment.

def list_available_years(db_path: str = DB_PATH):
    """Return a list of fiscal years for which data is stored in the DB."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM excluded_restricted_shares ORDER BY year;")
        return [row[0] for row in cur.fetchall()]