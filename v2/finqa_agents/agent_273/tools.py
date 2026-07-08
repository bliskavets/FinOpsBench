import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Helper utilities (kept private, not exposed as tools)
# -----------------------------------------------------------------------------

def _get_connection(path: Optional[Path] = None):
    """Return a fresh SQLite connection to the synthetic database."""
    if path is None:
        path = DB_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {path.resolve()}. Did you run the generator?"
        )
    return sqlite3.connect(str(path))

# -----------------------------------------------------------------------------
# TOOL 1: Fetch a cumulative return for a given entity at a given date label
# -----------------------------------------------------------------------------

def fetch_cumulative_return(entity: str, date_label: str) -> float:
    """
    Retrieve the cumulative total shareholder return (dividend-reinvested basis)
    for a specific entity on a specific date label.

    Arguments
    ---------
    entity : str
        Name of the company or index (case-insensitive, as stored in the DB).
    date_label : str
        The date label exactly as stored in the DB, e.g. "september2018".

    Returns
    -------
    float
        The cumulative return value.
    """
    con = _get_connection()
    try:
        cur = con.cursor()
        cur.execute(
            """
            SELECT cumulative_total_return
            FROM shareholder_returns
            WHERE lower(entity) = lower(?) AND date_label = ?
            """,
            (entity, date_label),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data found for entity '{entity}' at '{date_label}'.")
        return float(row[0])
    finally:
        con.close()

# -----------------------------------------------------------------------------
# TOOL 2: Compare two numeric values
# -----------------------------------------------------------------------------

def is_first_value_greater(first_value: float, second_value: float) -> bool:
    """
    Compare two numbers and return True iff the first number is strictly greater
    than the second.

    This intentionally generic utility forces multi-hop reasoning: an agent must
    fetch individual values first and then call this comparator to reach a
    conclusion.
    """
    return first_value > second_value
