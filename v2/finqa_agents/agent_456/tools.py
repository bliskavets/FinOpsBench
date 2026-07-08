import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"


def _query_single_value(query: str, params: tuple = ()) -> Union[int, float, None]:
    """Internal helper to fetch a single scalar value from the SQLite DB."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        result = cur.fetchone()
        return result[0] if result else None


def get_vehicle_count(line_of_business: str) -> int:
    """
    Obtain the approximate number of vehicles that belong to a given line of
    business.  The function hides the underlying SQL and returns the integer
    vehicle count so that higher-level reasoning can be performed without
    exposing raw database queries.

    Example:
        >>> get_vehicle_count("residential")
        7200
    """
    query = "SELECT num_vehicles FROM fleet WHERE line_of_business = ?;"
    result = _query_single_value(query, (line_of_business.lower(),))
    if result is None:
        raise ValueError(f"Unknown line_of_business '{line_of_business}'.")
    return int(result)


def compute_ratio(numerator: int, denominator: int) -> float:
    """
    Compute the ratio between two numeric quantities and round the result to two
    decimal places.  This abstraction separates the arithmetic logic from data
    retrieval so that an agent must combine multiple tools (multi-hop) to reach
    the final answer.

    Example:
        >>> num = get_vehicle_count("residential")
        >>> denom = get_vehicle_count("large-container")
        >>> compute_ratio(num, denom)
        1.73
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing ratio.")
    return round(numerator / denominator, 2)
