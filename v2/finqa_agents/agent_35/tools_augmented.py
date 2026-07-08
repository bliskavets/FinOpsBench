import sqlite3
from typing import List, Dict, Union, Tuple

"""
Augmented Toolset on top of the richer synthetic_finance.db schema.
All helper functions encapsulate SQL access so that an agent can only
interact with the database through these well-defined abstractions.
The path to the final answer intentionally involves several hops:
  1) Look-up entity → entity_id
  2) Look-up year   → year_id
  3) Retrieve cumulative return using both ids
  4) Compute percentage ratio
The file also exposes a handful of distracting / non-essential tools to
increase the search space for the agent.
"""

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# INTERNAL HELPERS (not intended to be used by the agent directly)
# ---------------------------------------------------------------------------

def _fetch_single_val(query: str, params: Tuple) -> Union[int, float, str, None]:
    """Utility to execute a SELECT that should yield exactly one column."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    con.close()
    if row is None:
        return None
    return row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    con.close()
    return rows

# ---------------------------------------------------------------------------
# PRIMARY TOOLS NEEDED TO SOLVE THE TASK
# ---------------------------------------------------------------------------

def find_entity_id(entity_name: str) -> int:
    """
    Return the unique identifier (id) of an entity whose *name* exactly
    matches the supplied string (case-insensitive).  Raises ValueError if
    the entity cannot be found.
    """
    eid = _fetch_single_val(
        "SELECT id FROM entities WHERE LOWER(name) = LOWER(?) LIMIT 1;",
        (entity_name.strip(),),
    )
    if eid is None:
        raise ValueError(f"No entity found with name '{entity_name}'.")
    return int(eid)


def get_year_id(year: int) -> int:
    """Return the internal id corresponding to the calendar *year*."""
    yid = _fetch_single_val(
        "SELECT id FROM years WHERE year = ? LIMIT 1;",
        (int(year),),
    )
    if yid is None:
        raise ValueError(f"No entry found for year {year} in years table.")
    return int(yid)


def get_cumulative_return(entity_id: int, year_id: int) -> float:
    """
    Fetch the cumulative shareholder return for the combination of
    (entity_id, year_id).  Raises ValueError if no such record exists.
    """
    val = _fetch_single_val(
        """
        SELECT cumulative_return
        FROM returns
        WHERE entity_id = ? AND year_id = ?
        LIMIT 1;
        """,
        (entity_id, year_id),
    )
    if val is None:
        raise ValueError(
            f"No return value for entity_id={entity_id} and year_id={year_id}."
        )
    return float(val)


def compute_percentage_ratio(part_value: float, base_value: float) -> str:
    """
    Compute (part_value / base_value * 100) rounded to the nearest whole
    number and append a '%' sign.
    Example
    -------
    >>> compute_percentage_ratio(61, 109)
    '56%'
    """
    if base_value == 0:
        raise ZeroDivisionError("Division by zero in percentage ratio.")
    pct = (part_value / base_value) * 100
    return f"{int(round(pct))}%"

# ---------------------------------------------------------------------------
# AUXILIARY / DISTRACTOR TOOLS (not required for the core solution)
# ---------------------------------------------------------------------------

def search_entities(name_fragment: str) -> List[Dict[str, Union[int, str]]]:
    """
    Return a list of entities whose names contain the *name_fragment*
    (case-insensitive).  Each list element is a dict with keys 'id' and
    'name'.  Useful when the exact official name of an entity is unknown.
    """
    rows = _fetch_all(
        "SELECT id, name FROM entities WHERE name LIKE ? ORDER BY name ASC;",
        (f"%{name_fragment.lower()}%",),
    )
    return [{"id": rid, "name": n} for rid, n in rows]


def list_entities_by_sector(sector_name: str) -> List[str]:
    """Return entity names that are linked to the given *sector_name*."""
    query = """
        SELECT e.name
        FROM entity_sector es
        JOIN sectors s ON s.id = es.sector_id
        JOIN entities e ON e.id = es.entity_id
        WHERE LOWER(s.name) = LOWER(?)
        ORDER BY e.name ASC;
    """
    rows = _fetch_all(query, (sector_name,))
    return [name for (name,) in rows]


def get_sectors_for_entity(entity_id: int) -> List[str]:
    """Return sector names associated with the *entity_id*."""
    rows = _fetch_all(
        """
        SELECT s.name
        FROM entity_sector es
        JOIN sectors s ON s.id = es.sector_id
        WHERE es.entity_id = ?
        ORDER BY s.name ASC;
        """,
        (entity_id,),
    )
    return [name for (name,) in rows]


def get_average_return_for_entity(entity_id: int) -> float:
    """Return the arithmetic mean of all stored cumulative returns for entity."""
    val = _fetch_single_val(
        "SELECT AVG(cumulative_return) FROM returns WHERE entity_id = ?;",
        (entity_id,),
    )
    return float(val) if val is not None else float('nan')


# Re-export the public names that should be visible for * import
__all__ = [
    "find_entity_id",
    "get_year_id",
    "get_cumulative_return",
    "compute_percentage_ratio",
    # Extra helpers
    "search_entities",
    "list_entities_by_sector",
    "get_sectors_for_entity",
    "get_average_return_for_entity",
]