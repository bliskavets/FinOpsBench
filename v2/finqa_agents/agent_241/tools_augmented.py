import sqlite3
from typing import Dict, List, Tuple, Union

"""
Augmented tool-set for interacting with the synthetic_finance.db database that was
created by `synthetic_db_generator_augmented.py`.

Design goals
------------
1.  Force multi-hop reasoning:  retrieving a simple business metric now requires
    at least three separate tools (region → id, commodity → id, volume lookup).
2.  Provide extra / distracting utilities so that an agent has to decide which
    combination yields the answer instead of being funneled directly toward a
    single obvious function.
3.  Keep the public interface human-readable; every function carries a concise
    docstring that explains *what* it returns but **never** hints at “this is
    the right tool for the question”.
"""

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exported)
# ---------------------------------------------------------------------------


def _run_single_value_query(query: str, params: Tuple = ()) -> Union[int, float, None]:
    """Execute a SELECT that returns a single scalar (first column of first row)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Core lookup tools – designed to be chained together
# ---------------------------------------------------------------------------


def get_region_id(region_name: str) -> int:
    """Return the primary-key identifier for the given *region name* (case-insensitive)."""
    region_id = _run_single_value_query(
        "SELECT region_id FROM regions WHERE lower(name) = lower(?) LIMIT 1;",
        (region_name,),
    )
    if region_id is None:
        raise ValueError(f"Region '{region_name}' not found in reference table.")
    return int(region_id)


def get_commodity_id(commodity_name: str) -> int:
    """Return the commodity_id for a given commodity label such as 'gas' or 'oil'."""
    commodity_id = _run_single_value_query(
        "SELECT commodity_id FROM commodities WHERE lower(name) = lower(?) LIMIT 1;",
        (commodity_name,),
    )
    if commodity_id is None:
        raise ValueError(f"Commodity '{commodity_name}' not found in reference table.")
    return int(commodity_id)


def get_volume(region_id: int, commodity_id: int, fiscal_year: int) -> float:
    """Fetch the production volume for the given (region, commodity, year) tuple.

    Parameters
    ----------
    region_id : int
        Identifier obtained from `get_region_id`.
    commodity_id : int
        Identifier obtained from `get_commodity_id`.
    fiscal_year : int
        Reporting year (e.g. 2011).
    """
    volume = _run_single_value_query(
        """
        SELECT volume
        FROM production_volumes
        WHERE region_id = ? AND commodity_id = ? AND fiscal_year = ?
        LIMIT 1;
        """,
        (region_id, commodity_id, fiscal_year),
    )
    if volume is None:
        raise ValueError(
            f"No recorded production volume for region_id={region_id}, commodity_id={commodity_id}, year={fiscal_year}."
        )
    return float(volume)


# ---------------------------------------------------------------------------
# Convenience math utility (no database access)
# ---------------------------------------------------------------------------


def calculate_percentage(part: float, whole: float, *, decimals: int = 2) -> str:
    """Return the ratio `part / whole * 100` formatted as a percentage string."""
    if whole == 0:
        raise ValueError("Cannot calculate percentage with a zero denominator.")
    pct = (part / whole) * 100
    return f"{pct:.{decimals}f}%"


# ---------------------------------------------------------------------------
# Additional / distraction helpers – *may* be useful in other tasks
# ---------------------------------------------------------------------------


def list_all_regions(onshore_only: bool = False) -> List[str]:
    """Return a list of region names.  If *onshore_only* is True, filter accordingly."""
    query = "SELECT name FROM regions" + (" WHERE onshore_offshore = 'onshore'" if onshore_only else "")
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query)
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_region_metadata(region_name: str) -> Dict[str, str]:
    """Return a dictionary with keys: country, onshore_offshore for the given region."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            "SELECT country, onshore_offshore FROM regions WHERE lower(name)=lower(?) LIMIT 1;",
            (region_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Region '{region_name}' not found.")
        return {"country": row[0], "onshore_offshore": row[1]}
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public exports
# ---------------------------------------------------------------------------

__all__ = [
    "get_region_id",
    "get_commodity_id",
    "get_volume",
    "calculate_percentage",
    "list_all_regions",
    "get_region_metadata",
]