import sqlite3
from typing import List

# Default path to the SQLite database created by `synthetic_db_generator.py`.
# All tools assume the DB file is located in the working directory unless
# an explicit path is provided via the optional `db_path` argument.
_DB_PATH = "synthetic_finance.db"


def _open_connection(db_path: str = _DB_PATH):
    """Utility: open a read-only SQLite connection to the finance DB."""
    # `uri=True` allows the immutable query parameter which makes the database
    # read-only.  If the file does not exist, the standard operational error
    # will be raised – it is fine for the test harness to catch that.
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ------------------------------------------------------------
# Primary domain-level tools (needed to solve the task)
# ------------------------------------------------------------

def get_pre_tax_catastrophe_loss(year: int, db_path: str = _DB_PATH) -> float:
    """Return the pre-tax catastrophe loss (in millions of USD) for the given calendar year.

    Parameters
    ----------
    year : int
        Calendar year of interest (e.g., 2010).
    db_path : str, optional
        Override path to the SQLite database file.

    Returns
    -------
    float
        The catastrophe loss amount for that year (millions USD).
    """
    conn = _open_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT pre_tax_loss FROM catastrophe_losses WHERE calendar_year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No catastrophe loss data found for year {year}.")
    return float(row[0])


def compute_ratio(numerator: float, denominator: float) -> float:
    """Compute the ratio `numerator / denominator`, rounded to two decimals.

    This is kept as a separate tool to enforce at least a two-hop reasoning path:
    the agent must first obtain the two required amounts (hop 1 & 2) and then call
    this math helper (hop 3) to derive the final answer.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for ratio computation cannot be zero.")
    return round(numerator / denominator, 2)


# ------------------------------------------------------------
# Supplementary convenience tools (not strictly needed but safe to expose)
# ------------------------------------------------------------

def list_available_years(db_path: str = _DB_PATH) -> List[int]:
    """Return a sorted list of calendar years for which catastrophe loss data is stored."""
    conn = _open_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT calendar_year FROM catastrophe_losses ORDER BY calendar_year;")
    years = [int(row[0]) for row in cur.fetchall()]
    conn.close()
    return years
