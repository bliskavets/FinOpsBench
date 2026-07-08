import sqlite3
from typing import List, Union

# NOTE: All tools operate on the SQLite database created by ``synthetic_db_generator.py``.
# If the file name or its location changes, update ``_DB_PATH`` accordingly.
_DB_PATH = "synthetic_finance.db"

###############################################################################
# Helper (internal use only)
###############################################################################

def _fetch_one(query: str, params: tuple) -> Union[float, None]:
    """Internal helper – executes *query* with *params* and returns the first
    column of the first row, or ``None`` if no row is found."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]

###############################################################################
# Public tools (exposed to the agent) – each tool *must* have a clear docstring.
###############################################################################

def get_available_entities() -> List[str]:
    """
    Return a list of all entities for which cumulative-return information is
    stored in the database.  Examples include "cadence design systems inc." and
    "s & p 500".
    """
    query = "SELECT DISTINCT entity FROM cumulative_returns ORDER BY entity;"
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query)
        return [row[0] for row in cur.fetchall()]


def get_available_dates_for_entity(entity: str) -> List[str]:
    """
    Given an *entity*, return the list of dates (as text strings) for which we
    have cumulative-return data, ordered chronologically in the format stored
    in the database.
    """
    query = (
        "SELECT date FROM cumulative_returns WHERE entity = ? ORDER BY date;"
    )
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, (entity,))
        return [row[0] for row in cur.fetchall()]


def get_cumulative_return(entity: str, date: str) -> float:
    """
    Retrieve the cumulative total shareholder-return index value *for a given
    entity* on a specific *date*.

    Example usage:
        >>> get_cumulative_return("cadence design systems inc.", "12/29/07")
        139.82
    """
    value = _fetch_one(
        """SELECT value FROM cumulative_returns
            WHERE entity = ? AND date = ?;""",
        (entity, date),
    )
    if value is None:
        raise ValueError(
            f"No cumulative-return value found for entity '{entity}' on '{date}'."
        )
    return float(value)


def subtract(value_a: float, value_b: float) -> float:
    """
    Simple arithmetic helper – returns *value_a* minus *value_b*.
    Provided as an explicit tool so that an agent can chain steps instead of
    performing mental math in-prompt.
    """
    return value_a - value_b
