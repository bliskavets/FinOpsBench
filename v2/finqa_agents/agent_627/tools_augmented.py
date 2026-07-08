import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

###############################################################################
#                          Internal DB helper                                 #
###############################################################################

def _run_query(query: str, params: tuple = ()):
    """Helper to execute a read-only SQL query against the augmented DB."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

###############################################################################
#                               PUBLIC TOOLS                                  #
###############################################################################


def get_projects_with_capacity_event(year: int, event_types: List[str]) -> List[str]:
    """
    Return a list of distinct project names that recorded *any* capacity event in
    the specified `year` whose `event_type` is contained in `event_types`.

    Parameters
    ----------
    year : int
        Calendar year to filter on (e.g., 2010)
    event_types : List[str]
        One or more event_type strings (case-insensitive) such as
        ["acquired", "commercial_ops"].
    """
    if not event_types:
        raise ValueError("event_types list must not be empty")

    # Build dynamic placeholders for the IN clause
    placeholders = ",".join(["?"] * len(event_types))
    sql = f"""
        SELECT DISTINCT p.project_name
        FROM projects AS p
        JOIN capacity_events AS ce ON ce.project_id = p.id
        WHERE ce.year = ?
          AND LOWER(ce.event_type) IN ({placeholders})
        ORDER BY p.project_name
    """
    params = (year, *[et.lower() for et in event_types])
    rows = _run_query(sql, params)
    return [name for (name,) in rows]


def get_project_capacity_for_year_event(project_name: str, year: int, event_types: List[str]) -> int:
    """
    Aggregate and return the total MW capacity for a single `project_name` that
    corresponds to events occurring in `year` and whose `event_type` is within
    `event_types`.

    Example
    -------
    get_project_capacity_for_year_event("nueva ventanas", 2010, ["acquired", "commercial_ops"])
    """
    if not event_types:
        raise ValueError("event_types list must not be empty")

    placeholders = ",".join(["?"] * len(event_types))
    sql = f"""
        SELECT COALESCE(SUM(ce.capacity_mw), 0)
        FROM projects AS p
        JOIN capacity_events AS ce ON ce.project_id = p.id
        WHERE LOWER(p.project_name) = LOWER(?)
          AND ce.year = ?
          AND LOWER(ce.event_type) IN ({placeholders})
    """
    params = (project_name, year, *[et.lower() for et in event_types])
    (total_mw,) = _run_query(sql, params)[0]
    return int(total_mw)


# ----------------------------- Distractor Tool ----------------------------- #


def get_average_capacity_for_fuel(fuel_type: str, year: int = 2010) -> float:
    """
    Return the *average* MW per event for the specified `fuel_type` across ALL
    capacity events that occurred in `year`, irrespective of event_type.

    This tool is NOT necessary to answer the main question but may appear
    attractive and thus serves as a potential distraction for autonomous
    agents.
    """
    sql = """
        SELECT AVG(ce.capacity_mw)
        FROM capacity_events ce
        JOIN projects p   ON p.id = ce.project_id
        JOIN fuels    f   ON f.id = p.fuel_id
        WHERE ce.year = ? AND LOWER(f.fuel_type) = LOWER(?)
    """
    (avg_val,) = _run_query(sql, (year, fuel_type)) [0]
    return float(avg_val) if avg_val is not None else 0.0

###############################################################################
#                              __all__                                         #
###############################################################################

__all__ = [
    "get_projects_with_capacity_event",
    "get_project_capacity_for_year_event",
    "get_average_capacity_for_fuel",
]