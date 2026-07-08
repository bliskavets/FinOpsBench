import sqlite3
from functools import lru_cache
from typing import Optional

DB_PATH = "synthetic_finance.db"

#######################################################################
# Internal helpers (not exposed as tools)                            #
#######################################################################

@lru_cache(maxsize=1)
def _get_connection(path: Optional[str] = None):
    """Return a cached sqlite3 connection to the synthetic database."""
    return sqlite3.connect(path or DB_PATH)

#######################################################################
# Exposed Tools                                                      #
#######################################################################

def get_price_for_entity_and_year(entity: str, year: int) -> float:
    """Return the price/value (in dollars) of the given entity for the specified year.

    Example: get_price_for_entity_and_year("jpmorgan_chase", 2017)  -> 203.07
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value FROM entity_prices
        WHERE entity = ? AND year = ?
        """,
        (entity.lower(), year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No price found for entity={entity} year={year}")
    return float(row[0])

def compute_percentage_decrease(initial_value: float, final_value: float) -> float:
    """Compute the percentual decrease between two numeric values.

    The formula used is ((initial - final) / initial) * 100.
    If initial_value == 0 an error is raised to avoid division by zero.
    """
    if initial_value == 0:
        raise ValueError("initial_value cannot be zero when computing percentage decrease")
    return ((initial_value - final_value) / initial_value) * 100

def compute_absolute_difference(value1: float, value2: float) -> float:
    """Return the absolute difference between two float values."""
    return abs(value1 - value2)

def format_as_percentage(value: float, decimals: int = 1) -> str:
    """Format a float as a percentage string with the requested decimal precision.

    Example: format_as_percentage(2.345, 1) -> "2.3%"
    """
    return f"{round(value, decimals)}%"