import sqlite3
from typing import List, Dict, Any

DB_PATH = "synthetic_finance.db"

def _get_connection() -> sqlite3.Connection:
    """Internal helper to get a read-only SQLite connection to the synthetic database."""
    return sqlite3.connect(DB_PATH)


def list_available_property_types() -> List[str]:
    """Return a list with all distinct property types present in the synthetic finance database.

    An agent may first want to discover which property categories exist before
    requesting further details about a specific one.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT property_type FROM property_summary ORDER BY property_type ASC;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_property_details(property_type: str) -> Dict[str, Any]:
    """Fetch detailed information about a single property category.

    Parameters
    ----------
    property_type : str
        The exact name of the property type for which to retrieve information
        (e.g., "triple-net", "seniors housing operating").

    Returns
    -------
    dict
        A dictionary with the keys: `property_type`, `noi`, `number_of_properties`.
        If the `property_type` does not exist, an empty dict is returned.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT property_type, noi, number_of_properties "
            "FROM property_summary WHERE property_type = ? LIMIT 1;",
            (property_type,)
        )
        row = cur.fetchone()
    if row is None:
        return {}
    return {
        "property_type": row[0],
        "noi": row[1],
        "number_of_properties": row[2],
    }


def calculate_sum(values: List[int]) -> int:
    """Return the arithmetic sum of all integers in *values*."""
    return sum(values)


__all__ = [
    "list_available_property_types",
    "get_property_details",
    "calculate_sum",
]