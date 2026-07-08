"""tools.py
-----------
A small collection of helper functions ("tools") that an agent can call in order
to retrieve data from the synthetic_finance.db database and transform it.  The
functions are deliberately granular so that an agent has to compose multiple
calls to arrive at the final answer, rather than obtaining it in a single hop.

The database expected is the one created by `synthetic_db_generator.py` and has
one table – `adjustments` – that stores the gross, tax and net figures related
to the cumulative-effect adjustment recognised on adoption of the new
accounting guidance for other-than-temporary impairments.

NOTE:  All tools hide the raw SQL behind a more human-readable API.  No direct
SQL access is exposed to the agent.
"""

import sqlite3
from typing import List, Tuple, Union

_DB_PATH = "synthetic_finance.db"  # default location created by the generator

# -----------------------------------------------------------------------------
# Internal utility (not exposed to the agent)
# -----------------------------------------------------------------------------

def _query_single_value(description: str) -> float:
    """Return the numeric amount for a given description from the DB.

    Parameters
    ----------
    description : str
        A keyword such as "gross", "tax" or "net" that uniquely identifies the
        adjustment type in the database.

    Returns
    -------
    float
        The amount stored in the database.  Values wrapped in parentheses in
        the original disclosure are stored as negative numbers in the DB and
        therefore may be negative here.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM adjustments
        WHERE LOWER(description) = LOWER(?)
        LIMIT 1
        """,
        (description,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No adjustment found with description '{description}'.")
    return float(row[0])

# -----------------------------------------------------------------------------
# Tools available to the agent
# -----------------------------------------------------------------------------

def get_adjustment_amount(adjustment_type: str) -> float:
    """Fetch the dollar amount for a specific adjustment type.

    Example usage
    -------------
    >>> get_adjustment_amount("gross")
    65658.0
    >>> get_adjustment_amount("tax")
    -8346.0
    """
    return _query_single_value(adjustment_type)


def list_available_adjustments() -> List[str]:
    """Return a list of adjustment descriptions that exist in the database."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT description FROM adjustments ORDER BY description")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def absolute_value(number: Union[int, float]) -> float:
    """Return the absolute (non-negative) value of a number.

    This can be useful when the tax amount is stored as a negative figure but
    the rate calculation requires the positive magnitude.
    """
    return abs(number)


def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float], rounding: int = 1) -> str:
    """Calculate `numerator / denominator * 100` and format as a percentage string.

    Parameters
    ----------
    numerator : int | float
        The part value – e.g., tax amount (positive value).
    denominator : int | float
        The whole value – e.g., gross amount.
    rounding : int, default 1
        Number of decimal places to round the result to.

    Returns
    -------
    str
        A human-readable percentage such as "12.7%".
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    percentage_value = (numerator / denominator) * 100
    formatted = f"{percentage_value:.{rounding}f}%"
    return formatted
