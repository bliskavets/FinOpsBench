import sqlite3
from functools import lru_cache
from typing import Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached connection to the SQLite DB.
    The connection is cached so that multiple tool calls reuse the same DB
    session, avoiding the overhead of establishing a connection each time.
    """
    return sqlite3.connect(DB_PATH)


def _fetch_cash_flow(year: int, activity_type: str = "investing") -> Optional[float]:
    """Low-level helper to fetch the raw cash-flow amount (in billions USD).

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2010).
    activity_type : str, default "investing"
        The cash-flow activity type to retrieve.

    Returns
    -------
    Optional[float]
        The amount in *billions* of USD as stored in the DB.  A negative number
        represents a cash out-flow (i.e., *used for* investing activities).  If
        the record is missing, ``None`` is returned.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_billion
        FROM   cash_flow_statement
        WHERE  year = ?
           AND activity_type = ?
        LIMIT 1;
        """,
        (year, activity_type),
    )
    row = cur.fetchone()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

def get_investing_cash_flow(year: int) -> float:
    """Return the absolute magnitude of the consolidated *net cash flows used*
    for investing activities for the specified ``year``.

    The underlying DB stores out-flows as *negative* numbers.  This tool returns
    the absolute value so that users can work directly with positive numbers
    representing *billions* of USD.

    Example
    -------
    ``get_investing_cash_flow(2010)  # -> 4.2``
    """
    amount = _fetch_cash_flow(year, "investing")
    if amount is None:
        raise ValueError(f"Investing cash-flow data for {year} not found.")
    return abs(amount)


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Calculate the percentage change from ``old_value`` to ``new_value``.

    The formula applied is: ``(new - old) / old * 100``
    """
    if old_value == 0:
        raise ZeroDivisionError("The old value is zero; cannot compute percentage change.")
    return (new_value - old_value) / old_value * 100.0


def format_as_percentage(value: float, decimals: int = 2) -> str:
    """Format a numeric value as a percentage string.

    Parameters
    ----------
    value : float
        The numeric percentage (e.g. ``31.25``).
    decimals : int, default 2
        Number of decimal places to show.

    Returns
    -------
    str
        Formatted percentage string, e.g. ``"31.25%"``
    """
    fmt = f"{{value:.{decimals}f}}%".format
    return fmt(value=value)
