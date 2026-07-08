#!/usr/bin/env python
"""
Step 6 – tools_augmented.py

High-level helper functions that sit on top of the *augmented* SQLite
schema created in **synthetic_db_generator_augmented.py**.

An agent cannot execute raw SQL – it must rely on these abstractions
to retrieve data.  Obtaining the final answer requires **multiple hops**:
    1. Discover which properties belong to the requested accounting
       classification (e.g. "SG&A").
    2. For each property, list its constituent buildings.
    3. For every building, fetch its individual square footage.
    4. Sum the numbers.

A handful of auxiliary / distraction tools are also offered.  They are
useful for exploration but *not* required by the optimal solution path.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any

###############################################################################
# Internal helpers (NOT exposed)
###############################################################################

_DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _get_con() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' is missing.  "
            "Run synthetic_db_generator_augmented.py first."
        )
    con = sqlite3.connect(_DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def _fetchall(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    with _get_con() as con:
        cur = con.execute(query, params)
        return cur.fetchall()

###############################################################################
# Core tool set – required for the shortest correct plan
###############################################################################

def get_properties_for_accounting_classification(classification_name: str) -> List[str]:
    """Return a list of *property names* that belong to the provided
    accounting classification (case-insensitive match).

    Example
    -------
    >>> get_properties_for_accounting_classification("SG&A")
    ['Store Support Center', 'Merchandising Innovation Center',
     'Petsense Corporate Headquarters']
    """
    rows = _fetchall(
        """
        SELECT p.name
          FROM properties AS p
          JOIN classifications AS c ON c.id = p.classification_id
         WHERE LOWER(c.name) = LOWER(?)
        ORDER BY p.name;
        """,
        (classification_name,),
    )
    return [row["name"] for row in rows]


def list_buildings_for_property(property_name: str) -> List[str]:
    """Given a *property_name*, return a list with the labels of all its
    buildings (ordered alphabetically).  Case-insensitive lookup.
    """
    rows = _fetchall(
        """
        SELECT b.label
          FROM buildings AS b
          JOIN properties AS p ON p.id = b.property_id
         WHERE LOWER(p.name) = LOWER(?)
        ORDER BY b.label;
        """,
        (property_name,),
    )
    if not rows:
        raise ValueError(f"Unknown property '{property_name}'.")
    return [row["label"] for row in rows]


def get_square_footage_for_building(property_name: str, building_label: str) -> int:
    """Return the *square_footage* (int) for the building identified by
    (*property_name*, *building_label*).  Both parameters are matched in
    a case-insensitive manner.  Raises ValueError if the pair does not
    exist.
    """
    rows = _fetchall(
        """
        SELECT b.square_footage
          FROM buildings AS b
          JOIN properties AS p ON p.id = b.property_id
         WHERE LOWER(p.name) = LOWER(?)
           AND LOWER(b.label) = LOWER(?);
        """,
        (property_name, building_label),
    )
    if not rows:
        raise ValueError(
            f"Building '{building_label}' not found for property '{property_name}'."
        )
    return int(rows[0]["square_footage"])

###############################################################################
# Auxiliary / distraction tools – *not* needed for the optimal path
###############################################################################

def list_all_classifications() -> List[str]:
    """Return the set of accounting classifications present in the DB."""
    rows = _fetchall("SELECT name FROM classifications ORDER BY name;")
    return [row["name"] for row in rows]


def get_property_location(property_name: str) -> str:
    """Return the location (city, state) string for *property_name*.  This
    information is irrelevant for the square-footage calculation but may
    be useful for exploratory agents.
    """
    rows = _fetchall(
        "SELECT location FROM properties WHERE LOWER(name) = LOWER(?);", (property_name,)
    )
    if not rows:
        raise ValueError(f"Unknown property '{property_name}'.")
    return rows[0]["location"]


def get_total_square_footage_for_classification(classification_name: str) -> int:
    """Direct aggregator that returns the SUM(square_footage) for the given
    classification.  This *does include* all buildings for all properties
    in that class.  The caveat – it also counts any classification, so an
    unsuspecting agent might call it with the wrong class (e.g. 'Cost of
    Sales') resulting in an incorrect answer.
    """
    rows = _fetchall(
        """
        SELECT SUM(b.square_footage) AS total
          FROM buildings AS b
          JOIN properties AS p  ON p.id = b.property_id
          JOIN classifications AS c ON c.id = p.classification_id
         WHERE LOWER(c.name) = LOWER(?);
        """,
        (classification_name,),
    )
    val = rows[0]["total"]
    return int(val) if val is not None else 0

###############################################################################
# Re-export public symbols
###############################################################################

__all__ = [
    # Core tools required for the reference plan
    "get_properties_for_accounting_classification",
    "list_buildings_for_property",
    "get_square_footage_for_building",
    # Distraction / utility tools
    "list_all_classifications",
    "get_property_location",
    "get_total_square_footage_for_classification",
]