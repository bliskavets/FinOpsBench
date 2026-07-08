#!/usr/bin/env python
"""
Step 3 – tools.py
A minimal but multi-hop tool layer that sits on top of the synthetic
SQLite database created in *synthetic_db_generator.py*.

Only high-level, human-readable helper functions are exposed – the agent
cannot issue raw SQL queries.  To obtain the final answer the agent will
have to:
    1. Retrieve which properties are classified as SG&A.
    2. For each of those properties request its square footage.
    3. Add the returned values together.

Two auxiliary tools that are **not** strictly necessary are also exposed
so that the action space contains tempting but irrelevant paths – this
increases the complexity of the environment.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any

_DB_PATH = Path(__file__).with_name("synthetic_finance.db")

###############################################################################
# Internal helpers – NOT exposed as tools
###############################################################################

def _get_connection() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"The database file '{_DB_PATH}' was not found. Run the "
            "synthetic_db_generator first."
        )
    return sqlite3.connect(_DB_PATH)


def _fetchall(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    with _get_connection() as con:
        con.row_factory = sqlite3.Row
        cur = con.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public tools (exported via __all__)
###############################################################################


def list_properties_by_classification(classification: str) -> List[str]:
    """Return a list with the **names** of all properties whose
    `accounting_classification` equals the supplied *classification*.

    Example usage:
        >>> list_properties_by_classification("SG&A")
        ['Store Support Center', 'Merchandising Innovation Center',
         'Petsense Corporate Headquarters']
    """
    rows = _fetchall(
        "SELECT name FROM properties WHERE accounting_classification = ?",
        (classification,),
    )
    return [row["name"] for row in rows]


def get_square_footage(property_name: str) -> int:
    """Return the `square_footage` (as an integer) for the property whose
    name matches *property_name* (case-insensitive).

    Raises ValueError if the property does not exist.
    """
    rows = _fetchall(
        "SELECT square_footage FROM properties WHERE LOWER(name) = LOWER(?)",
        (property_name,),
    )
    if not rows:
        raise ValueError(f"Unknown property: {property_name}")
    return int(rows[0]["square_footage"])


# ---------------------------------------------------------------------------
# Auxiliary / distractor tools – not required by the optimal plan
# ---------------------------------------------------------------------------

def list_all_properties() -> List[Dict[str, Any]]:
    """Return a list with *all* properties including their attributes.
    The agent could use it but will have to filter manually – this makes
    the path longer (potential distraction).
    """
    rows = _fetchall("SELECT name, location, square_footage, accounting_classification FROM properties")
    return [dict(row) for row in rows]


def get_distinct_accounting_classifications() -> List[str]:
    """Return the distinct accounting classifications present in the DB.
    Purely informational; not needed for the final computation.
    """
    rows = _fetchall("SELECT DISTINCT accounting_classification FROM properties")
    return [row["accounting_classification"] for row in rows]


__all__ = [
    "list_properties_by_classification",
    "get_square_footage",
    "list_all_properties",
    "get_distinct_accounting_classifications",
]
