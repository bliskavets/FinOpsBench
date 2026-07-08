import sqlite3
from functools import lru_cache

"""
This module exposes high-level helpers ("tools") that an agent can invoke to
retrieve accounting allowance balances and to perform common finance math.
The goal is to hide raw SQL access and instead provide focused, human-readable
operations that can be chained together to solve the task.
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DEFAULT_DB_PATH = "synthetic_finance.db"

@lru_cache(maxsize=None)
def _get_connection(db_path: str = _DEFAULT_DB_PATH):
    """Return a cached SQLite connection so multiple tool calls share it."""
    return sqlite3.connect(db_path)

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_dec31_allowance_balance(year: int, db_path: str = _DEFAULT_DB_PATH) -> int:
    """Return the allowance balance (in USD thousands) as of December 31 for the specified fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year whose 12/31 balance is requested (e.g., 2010).
    db_path : str, optional
        Path to the SQLite database.  Defaults to ``synthetic_finance.db``.

    Returns
    -------
    int
        The allowance balance stored in the database.
    """
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT balance_dec31_usd
        FROM   allowance_balances
        WHERE  year = ?
        """,
        (year,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No allowance balance found for year {year}.")
    return row[0]


def compute_percentage_change(new_value: int, old_value: int) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    The formula used is ``(new − old) / old * 100``.  A negative result
    indicates a decrease.

    Returns
    -------
    float
        The percentage change expressed as a floating-point number.
    """
    if old_value == 0:
        raise ValueError("Cannot compute percentage change when old_value is zero.")
    return (new_value - old_value) / old_value * 100


__all__ = [
    "get_dec31_allowance_balance",
    "compute_percentage_change",
]