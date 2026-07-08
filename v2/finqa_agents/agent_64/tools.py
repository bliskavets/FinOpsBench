import sqlite3
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helpers (NOT a tool – these are private utility functions)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a connection to the synthetic finance database.

    The generator created the file with the default name ``synthetic_finance.db``.
    We open it in read-only mode so tools cannot accidentally mutate data.
    """
    # URI mode with immutable=1     → guarantees read-only access
    return sqlite3.connect("file:synthetic_finance.db?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are the only functions the agent will see and can call
# ---------------------------------------------------------------------------

def list_available_entities() -> List[str]:
    """Return a list of all entities (companies / indices) stored in the database."""
    conn = _get_connection()
    cur = conn.execute("SELECT DISTINCT entity FROM stock_performance ORDER BY entity;")
    entities = [row[0] for row in cur.fetchall()]
    conn.close()
    return entities


def get_cumulative_value(entity: str, report_date: str) -> Optional[float]:
    """Retrieve the cumulative value (dividends reinvested) for a single entity on a given date.

    Parameters
    ----------
    entity : str
        The exact name of the entity, e.g. "apple inc." or "s&p 500 index".
    report_date : str
        The date in ISO format (YYYY-MM-DD). Only dates present in the DB will return data.

    Returns
    -------
    float | None
        The cumulative value (base = 100) if present, otherwise ``None``.
    """
    conn = _get_connection()
    cur = conn.execute(
        """SELECT cumulative_value
               FROM stock_performance
              WHERE entity = ? AND report_date = ?;""",
        (entity, report_date),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def calculate_return_percentage(initial_value: float, final_value: float) -> float:
    """Given a starting and ending cumulative value, compute the total return percentage.

    Example: initial 100, final 431 → (431 − 100) = 331 (%).
    """
    if initial_value is None or final_value is None:
        raise ValueError("Both initial and final values must be provided.")
    return final_value - initial_value


def calculate_outperformance(return_a: float, return_b: float) -> float:
    """Compute how much *return_a* exceeds *return_b* (in percentage points)."""
    return return_a - return_b
