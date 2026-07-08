import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###########################################################################
# Internal helper (NOT exposed to the agent)                              #
###########################################################################

def _query_index_value(index_name: str, valuation_date: str) -> Optional[float]:
    """Return the value for the given index on the specified valuation date.

    The function silently returns ``None`` if the pair is not present in the
    database. It is an internal helper and is *not* meant to be called by an
    agent directly. Public wrappers (tools) are defined further below.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM index_values
        WHERE index_name = ? AND valuation_date = ?
        """,
        (index_name.lower(), valuation_date),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])

###########################################################################
# Public tools                                                             #
###########################################################################

def get_initial_investment_value(index_name: str) -> float:
    """Return the baseline cumulative-return value (12/31/2007) for the index.

    Parameters
    ----------
    index_name : str
        Name of the index, for example "s&p 500" or "valero common stock".

    Returns
    -------
    float
        The cumulative-return value that corresponds to 31-Dec-2007. If the
        index is not present, the tool raises ``ValueError``.
    """
    date_key = "2007-12-31"
    value = _query_index_value(index_name, date_key)
    if value is None:
        raise ValueError(f"Initial value for index '{index_name}' was not found.")
    return value


def get_final_value_2012(index_name: str) -> float:
    """Return the cumulative-return value for 12/31/2012.

    Parameters
    ----------
    index_name : str
        Name of the index.

    Returns
    -------
    float
        The cumulative-return value on 31-Dec-2012. Raises ``ValueError`` if
        the value is missing.
    """
    date_key = "2012-12-31"
    value = _query_index_value(index_name, date_key)
    if value is None:
        raise ValueError(f"Final 2012 value for index '{index_name}' was not found.")
    return value


def calculate_percentage_growth(start_value: float, end_value: float) -> float:
    """Compute percentage growth between two numerical values.

    Given a *start_value* and an *end_value*, this tool returns the percentage
    change using the formula ::

        ((end_value - start_value) / start_value) * 100

    The result is a Python ``float`` retaining full precision (no rounding is
    performed inside the tool).
    """
    if start_value == 0:
        raise ValueError("Start value must be non-zero when calculating growth.")
    return ((end_value - start_value) / start_value) * 100.0
