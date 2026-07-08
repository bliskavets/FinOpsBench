"""tools_augmented.py

An expanded set of **human-readable** helper functions that expose a
SAFE, LIMITED surface of the augmented synthetic database created by
`synthetic_db_generator_augmented.py`.

The schema is purposely split across several tables so that answering a
seemingly simple question (average berth capacity of two ships) requires
multiple hops:

    cruise_lines  →  ships  →  ship_specs

No function gives direct SQL access – every query is wrapped in a clear
business-level abstraction.  Several extra, but irrelevant, helpers are
included to lure naïve agents toward dead ends.
"""

from __future__ import annotations

import sqlite3
import os
from typing import List, Dict, Tuple, Any, Optional

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT exported)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple[Any, ...] = ()) -> Optional[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


# ---------------------------------------------------------------------------
# Public tools (exported via __all__)
# ---------------------------------------------------------------------------


def get_cruise_line_profile(line_name: str) -> Dict[str, Any]:
    """Return a small profile of a cruise line.

    Output keys: id, headquarters, year_founded. If the line does not
    exist an empty dict is returned.
    """
    row = _fetchone(
        "SELECT id, headquarters, year_founded FROM cruise_lines WHERE name = ?",
        (line_name,),
    )
    if row is None:
        return {}
    cid, hq, founded = row
    return {"id": cid, "headquarters": hq, "year_founded": founded}


def list_ship_names_for_cruise_line(line_name: str) -> List[str]:
    """List **names** of all ships operated by *line_name* in alphabetical
    order.  Returns an empty list if the cruise line is unknown or has no
    registered vessels.
    """
    rows = _fetchall(
        """
        SELECT s.name
        FROM ships AS s
        JOIN cruise_lines AS c ON s.cruise_line_id = c.id
        WHERE c.name = ?
        ORDER BY s.name
        """,
        (line_name,),
    )
    return [r[0] for r in rows]


def get_ship_spec(ship_name: str, spec_key: str) -> Any:
    """Return the *spec_value* for a given (ship_name, spec_key) pair.

    The value is automatically converted to an `int` when the underlying
    text is purely numeric; otherwise the raw string is returned. If the
    spec or ship does not exist, `None` is returned.
    """
    row = _fetchone(
        """
        SELECT spec_value
        FROM ship_specs
        WHERE ship_id = (SELECT id FROM ships WHERE name = ?) AND spec_key = ?
        """,
        (ship_name, spec_key),
    )
    if row is None:
        return None
    val = row[0]
    if isinstance(val, str) and val.isdigit():
        return int(val)
    try:
        # handle accidentally stored floats like "1900.0"
        return int(float(val))
    except Exception:
        return val


# ------------------------ Distractor helpers --------------------------------


def list_route_regions_for_ship(ship_name: str) -> List[str]:
    """Return the distinct geographic regions a ship sails to (purely
    flavour data, not needed for berth calculations)."""
    rows = _fetchall(
        """
        SELECT DISTINCT region FROM routes
        WHERE ship_id = (SELECT id FROM ships WHERE name = ?)
        ORDER BY region
        """,
        (ship_name,),
    )
    return [r[0] for r in rows]


def get_ship_gross_tonnage(ship_name: str) -> Optional[int]:
    """Return *gross_tonnage* spec for a ship.  Included only as a decoy.
    Returns `None` if the information is missing."""
    val = get_ship_spec(ship_name, "gross_tonnage")
    if isinstance(val, int):
        return val
    return None


__all__ = [
    "get_cruise_line_profile",
    "list_ship_names_for_cruise_line",
    "get_ship_spec",
    "list_route_regions_for_ship",
    "get_ship_gross_tonnage",
]