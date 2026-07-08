import os
import sqlite3
from typing import List

# Default path to the sqlite database.  A caller can override it by setting the
# environment variable ``FINANCE_DB_PATH``.
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Open a read-only connection to the synthetic finance database."""
    # `uri=True` allows us to open the DB in read-only mode, which is a bit safer.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#                             TOOL DEFINITIONS
# ---------------------------------------------------------------------------

def get_cumulative_return(entity: str, date: str) -> float:
    """Return the cumulative total return for *entity* on *date*.

    Parameters
    ----------
    entity : str
        The exact name (case-insensitive) of the entity, e.g. ``"netapp inc ."``.
    date : str
        Fiscal year end date in the format that appears in the disclosure, e.g.
        ``"4/14"``.

    Returns
    -------
    float
        The numerical value of the cumulative total return.  The value is
        expressed on a $100 base (e.g. 197.58 means +97.58 %).
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
          FROM cumulative_returns
         WHERE lower(entity) = lower(?)
           AND date = ?
        """,
        (entity, date),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(
            f"No cumulative return found for entity '{entity}' on date '{date}'."
        )

    return float(row[0])


def calculate_difference(value_a: float, value_b: float) -> float:
    """Calculate *value_a – value_b* and round the result to two decimals.

    This helper exists as a separate tool so that an agent must perform at
    least two tool calls (fetch each value, then compute the difference) to
    reach the final answer.
    """
    return round(value_a - value_b, 2)
