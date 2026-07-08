"""tools_augmented.py – Extended toolset operating on the augmented
synthetic_finance.db created by synthetic_db_generator_augmented.py.
All helpers expose *human-readable* wrappers so that an LLM agent can
chain them to ultimately answer the Cadence vs S&P 500 question, while
also providing many extra – potentially distracting – capabilities.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Dict, List, Optional

###############################################################################
# Internal configuration                                                       #
###############################################################################

_DB_PATH = "synthetic_finance.db"

###############################################################################
# Low-level INTERNAL helpers (not exposed to the agent directly)              #
###############################################################################

def _fetch_one(query: str, params: tuple) -> Optional[tuple]:
    """Execute *query* with *params* and return the first row (or ``None``)."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()

###############################################################################
# Public tools – everything below is visible to the agent                      #
###############################################################################

# --------------------------------------------------------------------------- #
# Dimension resolution helpers                                                 #
# --------------------------------------------------------------------------- #

def list_all_entities() -> List[str]:
    """Return the full list of entities that exist in the database, ordered
    alphabetically."""
    query = "SELECT name FROM entities ORDER BY name;"
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query)
        return [row[0] for row in cur.fetchall()]

def get_entity_id(entity_name: str) -> int:
    """Return the *numeric* identifier for ``entity_name``.  Raises a
    ``ValueError`` if the entity is unknown."""
    row = _fetch_one("SELECT id FROM entities WHERE name = ?;", (entity_name,))
    if row is None:
        raise ValueError(f"Unknown entity: {entity_name!r}")
    return int(row[0])

def list_all_dates() -> List[str]:
    """Return every date stored in the database (textual representation)."""
    query = "SELECT date FROM dates ORDER BY date;"
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query)
        return [r[0] for r in cur.fetchall()]

def get_date_id(date_str: str) -> int:
    """Return the *numeric* identifier for ``date_str``.  Raises if unknown."""
    row = _fetch_one("SELECT id FROM dates WHERE date = ?;", (date_str,))
    if row is None:
        raise ValueError(f"Unknown date: {date_str!r}")
    return int(row[0])

# --------------------------------------------------------------------------- #
# Fact table access                                                            #
# --------------------------------------------------------------------------- #

def get_cumulative_return_by_ids(entity_id: int, date_id: int) -> float:
    """Given numeric identifiers, return the cumulative return *value*.
    Example:
        eid = get_entity_id("cadence design systems inc.")
        did = get_date_id("12/29/07")
        val = get_cumulative_return_by_ids(eid, did)
    """
    row = _fetch_one(
        """
        SELECT value FROM cumulative_returns
        WHERE entity_id = ? AND date_id = ?;""",
        (entity_id, date_id),
    )
    if row is None:
        raise ValueError(
            f"No cumulative-return record for entity_id={entity_id}, date_id={date_id}."
        )
    return float(row[0])

# Convenience thin-wrapper (still requires two hops: id resolution + call)

def get_cumulative_return(entity_name: str, date_str: str) -> float:
    """Shortcut that internally resolves IDs but still relies on the same data
    model. Provided mainly for debugging; agents *can* use it, but reaching
    the answer through the ID-based path is possible and encouraged."""
    return get_cumulative_return_by_ids(
        get_entity_id(entity_name), get_date_id(date_str)
    )

# --------------------------------------------------------------------------- #
# Simple arithmetic / formatting helpers                                       #
# --------------------------------------------------------------------------- #

def subtract(value_a: float, value_b: float) -> float:
    """Return *value_a minus value_b* (convenience arithmetic tool)."""
    return value_a - value_b

def format_as_percentage(value: float, decimals: int = 2) -> str:
    """Format *value* with ``decimals`` digits and a trailing percent sign.
    Example: ``format_as_percentage(-43.051) -> '-43.05%'``"""
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(value)

# --------------------------------------------------------------------------- #
# Distractor / supplemental information tools                                  #
# --------------------------------------------------------------------------- #

def get_index_metadata(entity_name: str) -> Dict[str, str]:
    """Return a JSON-serialisable dictionary with miscellaneous metadata about
    ``entity_name`` (year of inception, region, etc.). This information is *not*
    necessary for the main task but may look useful at first glance."""
    row = _fetch_one(
        """
        SELECT inception_year, region, sector_focus
        FROM   index_metadata AS m
        JOIN   entities        AS e ON m.entity_id = e.id
        WHERE  e.name = ?;""",
        (entity_name,),
    )
    if row is None:
        raise ValueError(f"No metadata for entity {entity_name!r}")
    keys = ["inception_year", "region", "sector_focus"]
    return dict(zip(keys, row))

def list_entities_by_region(region: str) -> List[str]:
    """Return entities whose *metadata* indicates they belong to ``region``.
    Mostly included as additional noise."""
    query = (
        """
        SELECT e.name
        FROM   entities e
        JOIN   index_metadata m ON m.entity_id = e.id
        WHERE  m.region = ?
        ORDER BY e.name;"""
    )
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, (region,))
        return [row[0] for row in cur.fetchall()]

###############################################################################
# Convenience: when run as a script, print a short catalogue of available     #
# tools so that developers / evaluators can inspect them quickly.             #
###############################################################################

if __name__ == "__main__":
    catalog = {
        "list_all_entities": list_all_entities.__doc__,
        "get_entity_id": get_entity_id.__doc__,
        "list_all_dates": list_all_dates.__doc__,
        "get_date_id": get_date_id.__doc__,
        "get_cumulative_return_by_ids": get_cumulative_return_by_ids.__doc__,
        "get_cumulative_return": get_cumulative_return.__doc__,
        "subtract": subtract.__doc__,
        "format_as_percentage": format_as_percentage.__doc__,
        "get_index_metadata": get_index_metadata.__doc__,
        "list_entities_by_region": list_entities_by_region.__doc__,
    }
    print(json.dumps(catalog, indent=2))