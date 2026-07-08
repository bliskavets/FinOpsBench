import sqlite3
from typing import Union

_DB_PATH = "synthetic_finance.db"  # default path that will be created by synthetic_db_generator.py


def _get_connection():
    """Internal helper to obtain a connection to the synthetic SQLite DB."""
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Main tools that will be exposed to the agent
# ---------------------------------------------------------------------------

def get_vested_award_fair_value(year: Union[int, str]) -> float:
    """
    Retrieve the total fair value (in millions of dollars) of incentive/performance
    unit share and restricted stock/unit awards that VESTED during the specified
    calendar year.

    Example usage:
        >>> get_vested_award_fair_value(2013)
        63.0
    """
    year_int = int(year)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT fair_value_million FROM award_fair_value_vested WHERE year = ?",
            (year_int,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No fair-value data stored for year {year_int}.")
        return float(row[0])


def add_numbers(a: Union[int, float, str], b: Union[int, float, str]) -> float:
    """
    Simple utility tool that returns the arithmetic sum of two numeric values.
    Provided to enable an agent to combine separate pieces of numerical
    information retrieved via other tools.

    Example usage:
        >>> add_numbers(63, 55)
        118.0
    """
    try:
        return float(a) + float(b)
    except Exception as exc:
        raise ValueError("Both arguments to add_numbers must be numeric.") from exc
