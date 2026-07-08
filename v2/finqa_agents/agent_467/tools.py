import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location used by the db generator

# ------------------------------
# Helper (internal, not a tool)
# ------------------------------

def _query_single_value(query: str, params: tuple) -> Optional[int]:
    """Utility that runs a SELECT returning a single integer value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

# --------------------
# Exposed Tools
# --------------------

def get_min_permitted_percent(asset_class: str) -> int:
    """Return the minimum permitted percentage for a given pension asset class.

    Parameters
    ----------
    asset_class : str
        The name of the asset class (case-insensitive match).

    Returns
    -------
    int
        The minimum percentage value that the company allows for this asset
        class in the pension plan.
    """
    result = _query_single_value(
        """SELECT min_percent FROM asset_class_ranges 
               WHERE LOWER(asset_class)=LOWER(?)""",
        (asset_class,),
    )
    if result is None:
        raise ValueError(f"Asset class '{asset_class}' not found in database.")
    return int(result)


def get_max_permitted_percent(asset_class: str) -> int:
    """Return the maximum permitted percentage for a given pension asset class.

    Same semantics as get_min_permitted_percent but for the maximum column.
    """
    result = _query_single_value(
        """SELECT max_percent FROM asset_class_ranges 
               WHERE LOWER(asset_class)=LOWER(?)""",
        (asset_class,),
    )
    if result is None:
        raise ValueError(f"Asset class '{asset_class}' not found in database.")
    return int(result)


def calculate_percentage_difference(min_percent: int, max_percent: int) -> int:
    """Calculate the percentage-point difference between two values.

    This generic arithmetic tool purposefully isolates the numerical step so
    that an agent has to combine database look-ups with a separate reasoning
    call to obtain the final answer.
    """
    if max_percent < min_percent:
        raise ValueError("max_percent must be greater than or equal to min_percent")
    return max_percent - min_percent