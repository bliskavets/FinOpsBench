"""
Augmented tool layer for the synthetic environment
-------------------------------------------------
These helpers sit **on top of** the richer database produced by
`synthetic_db_generator_augmented.py`.

Design principles:
1.  No direct SQL access for an agent – everything must happen through the
    functions defined here.
2.  The agent must perform multi-hop reasoning.  Therefore we expose *partial*
    views of the data instead of a single "give me the answer" helper.
3.  Some helpers intentionally surface distracting information so that an
    un-careful agent may take an incorrect path (e.g., summing capacities for
    inactive plants).  The correct solution path, however, remains available
    and uses only the tools below.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional

_DB_PATH: str = "synthetic_finance.db"  # location created by the augmented DB generator

# ---------------------------------------------------------------------------
# Utility – internal, *not* intended to be called by the agent.
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Core tools (useful to answer the MW-capacity question)
# ---------------------------------------------------------------------------

def list_plants_by_reactor_type(reactor_type: str, *, active_only: bool = True) -> List[str]:
    """Return plant names that have at least one reactor of *reactor_type*.

    Parameters
    ----------
    reactor_type : str
        The canonical name of the reactor, e.g. "boiling water".
    active_only : bool, default True
        If True (default) filter out plants whose *status* is "inactive".

    Example
    -------
    >>> list_plants_by_reactor_type("boiling water")
    ["pilgrim", "fitzpatrick", "vermont yankee"]
    """
    query = (
        """
        SELECT DISTINCT p.plant_name
        FROM plants AS p
        JOIN reactors       r  ON r.plant_id = p.id
        JOIN reactor_types rt  ON rt.id       = r.reactor_type_id
        WHERE LOWER(rt.type_name) = LOWER(?)
        """
        + (" AND p.status = 'active'" if active_only else "")
        + " ORDER BY p.plant_name COLLATE NOCASE;"
    )
    rows = _fetchall(query, (reactor_type,))
    return [row[0] for row in rows]


def get_reactor_capacities_for_plant(plant_name: str) -> List[int]:
    """Return *all* reactor capacities (MW) for the given plant.

    The list can contain multiple entries if the plant is multi-unit.
    If the plant is unknown, an empty list is returned.
    """
    query = (
        """
        SELECT r.capacity_mw
        FROM   reactors r
        JOIN   plants   p ON p.id = r.plant_id
        WHERE  LOWER(p.plant_name) = LOWER(?)
        ORDER  BY r.id;
        """
    )
    rows = _fetchall(query, (plant_name,))
    return [int(r[0]) for r in rows]


def get_plant_status(plant_name: str) -> Optional[str]:
    """Return the current *status* ("active" / "inactive") of a plant.

    If the plant does not exist, None is returned.
    """
    query = "SELECT status FROM plants WHERE LOWER(plant_name) = LOWER(?) LIMIT 1;"
    rows = _fetchall(query, (plant_name,))
    return rows[0][0] if rows else None

# ---------------------------------------------------------------------------
# Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

def count_regulatory_events(plant_name: str) -> int:
    """Return the number of recorded regulatory events for *plant_name*.

    This information is irrelevant to the MW-capacity question but may look
    appealing to a cursory agent.
    """
    query = (
        """
        SELECT COUNT(*)
        FROM regulatory_events re
        JOIN plants p ON p.id = re.plant_id
        WHERE LOWER(p.plant_name) = LOWER(?);
        """
    )
    rows = _fetchall(query, (plant_name,))
    return int(rows[0][0]) if rows else 0


def list_all_reactor_types() -> List[str]:
    """Return a list of *all* reactor type names known to the database.

    This broader view includes similar sounding types such as
    "advanced boiling water" which, if mishandled, can lead to an incorrect
    calculation.
    """
    rows = _fetchall("SELECT type_name FROM reactor_types ORDER BY type_name COLLATE NOCASE;")
    return [r[0] for r in rows]
