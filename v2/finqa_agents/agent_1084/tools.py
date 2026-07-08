import sqlite3
from typing import List, Optional

# -----------------------------------------------------------------------------
# Tool layer (basic version)
# -----------------------------------------------------------------------------
# The agent will NOT have direct SQL access.  It can only obtain information via
# the high-level helper functions defined below.  These helpers are deliberately
# scoped so that the agent has to combine more than one tool call in order to
# reach the final answer.
# -----------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


# ------------------------- Core / useful tools --------------------------------

def get_plants_by_reactor_type(reactor_type: str) -> List[str]:
    """Return a list of plant names that use a given reactor type.

    Example:
        >>> get_plants_by_reactor_type("boiling water")
        ["pilgrim", "fitzpatrick", "vermont yankee"]
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT plant_name
        FROM nuclear_plants
        WHERE LOWER(reactor_type) = LOWER(?)
        ORDER BY plant_name COLLATE NOCASE;
        """,
        (reactor_type,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_capacity_for_plant(plant_name: str) -> Optional[int]:
    """Return the capacity (MW) for a single plant, or None if not found."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT capacity_mw
        FROM nuclear_plants
        WHERE LOWER(plant_name) = LOWER(?)
        LIMIT 1;
        """,
        (plant_name,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else int(row[0])


# -------------------------- Distraction helpers ------------------------------

def get_market_for_plant(plant_name: str) -> Optional[str]:
    """Return the ISO/RTO market for a plant (not needed to answer the MW question)."""
    # In this minimal DB the field isn't present, but we add this tool purposely
    # to create a dead-end: it always returns None.
    return None
