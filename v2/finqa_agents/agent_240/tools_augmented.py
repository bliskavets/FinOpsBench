import sqlite3
from typing import List, Dict, Tuple, Union
import os

"""
Extended toolset for the *augmented* synthetic finance database created by
`synthetic_db_generator_augmented.py`.

Key design ideas
================
1.  Information is spread across several tools so an agent needs to plan a
    multi-step chain (e.g. resolve a property name -> id, then fetch stats for
    two years, then perform arithmetic on its side).
2.  A handful of extra, non-essential helpers are exposed as potential
    distractors – they do not help answer the current question but may look
    tempting.
3.  Direct SQL access is **not** possible; every helper wraps an internal
    query.
"""

# ---------------------------------------------------------------------------
# Global database path (can be overridden via environment variable)
# ---------------------------------------------------------------------------
DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal utilities (NOT visible to the agent)
# ---------------------------------------------------------------------------

def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Return all rows for the provided SELECT statement."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_one(query: str, params: tuple = ()) -> Union[tuple, None]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_all_properties() -> List[str]:
    """Return a lexicographically sorted list with the *names* of **all** properties.

    The list is useful for reconnaissance but by itself does not give any
    statistical figures.
    """
    rows = _fetch_all("SELECT name FROM properties ORDER BY name ASC")
    return [r[0] for r in rows]


def get_property_id_by_name(name: str) -> int:
    """Translate a human-readable *property name* to its internal integer ID.

    Parameters
    ----------
    name : str
        Exact property name (case-sensitive match).
    Returns
    -------
    int
        Internal `property_id` used across other tables.
    """
    row = _fetch_one("SELECT property_id FROM properties WHERE name = ?", (name,))
    if row is None:
        raise ValueError(f"Property with name '{name}' not found.")
    return int(row[0])


def get_property_category(property_id: int) -> str:
    """Return the category (industrial / office / retail / …) for a property."""
    row = _fetch_one(
        "SELECT category FROM properties WHERE property_id = ?", (property_id,)
    )
    if row is None:
        raise ValueError("Unknown property_id supplied.")
    return str(row[0])


def get_average_rent_psf(property_id: int, year: int) -> float:
    """Return the *average annual rent per square foot* for a given property & year."""
    row = _fetch_one(
        "SELECT avg_rent_psf FROM rent_stats WHERE property_id = ? AND year = ?",
        (property_id, year),
    )
    if row is None:
        raise ValueError("Rent data not available for that combination.")
    return float(row[0])


def get_rent_series(property_id: int, start_year: int, end_year: int) -> Dict[int, float]:
    """Fetch a dict mapping *year -> rent* for a closed interval [start_year, end_year]."""
    rows = _fetch_all(
        """
        SELECT year, avg_rent_psf
        FROM rent_stats
        WHERE property_id = ? AND year BETWEEN ? AND ?
        ORDER BY year ASC
        """,
        (property_id, start_year, end_year),
    )
    return {int(year): float(rent) for year, rent in rows}


def list_industrial_property_ids() -> List[int]:
    """Return IDs of all properties whose `category` is 'industrial'.

    Potentially useful filter but may still include multiple irrelevant
    candidates.
    """
    rows = _fetch_all("SELECT property_id FROM properties WHERE category = 'industrial'")
    return [int(r[0]) for r in rows]


def get_occupancy_rate(property_id: int, year: int) -> float:
    """Return the occupancy percentage for (property, year).  Mostly a distractor."""
    row = _fetch_one(
        "SELECT occupancy_pct FROM occupancy_stats WHERE property_id = ? AND year = ?",
        (property_id, year),
    )
    if row is None:
        raise ValueError("Occupancy data not found for that combination.")
    return float(row[0])
