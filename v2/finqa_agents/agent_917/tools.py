import sqlite3
from typing import Optional

# Path to the SQLite database that is created by `synthetic_db_generator.py`.
DB_PATH = "synthetic_finance.db"


def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a read-only connection to the synthetic finance database."""
    path = db_path or DB_PATH
    # The URI trick (mode=ro) opens the DB in read-only mode so that agents
    # cannot mutate the data.
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tool 1: obtain a single financial metric value for a given fiscal year
# ---------------------------------------------------------------------------

def get_metric_value(metric_name: str, fiscal_year: int) -> float:
    """
    Retrieve the amount (in millions) for a specific financial *metric* and
    *fiscal_year*.

    Parameters
    ----------
    metric_name : str
        The name of the financial metric (e.g. "segment income", "net sales").
    fiscal_year : int
        The four-digit fiscal year (e.g. 2019).

    Returns
    -------
    float
        The numeric value stored in the database, expressed in millions.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """SELECT amount_mil
                   FROM financial_metrics
                  WHERE metric       = ?
                    AND fiscal_year  = ?;""",
            (metric_name.lower(), fiscal_year),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"Value for metric '{metric_name}' in {fiscal_year} not found.")

    return row[0]


# ---------------------------------------------------------------------------
# Tool 2: compute percentage change between two numeric values
# ---------------------------------------------------------------------------

def compute_percentage_change(new_value: float, old_value: float, precision: int = 2) -> str:
    """
    Compute the percentage change from *old_value* to *new_value* and format
    the result as a string with a '%' sign.

    Example
    -------
    >>> compute_percentage_change(1790.2, 1707.6)
    '4.84%'
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must not be zero when computing percentage change.")

    pct = (new_value - old_value) / old_value * 100.0
    return f"{pct:.{precision}f}%"