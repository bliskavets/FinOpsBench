import sqlite3
from typing import List, Dict, Optional

"""Augmented tool-layer for the railroad-mileage synthetic environment.
Every function defined below is a *tool* that an autonomous agent can invoke
through the smol-agents Tool interface.  Direct SQL access is *not* exposed –
all queries are wrapped into narrowly-scoped helper functions so that the
agent has to compose several calls to solve the task.
"""

###########################################################################
# Internal helpers – *NOT* exposed to the agent.
###########################################################################

_DB_PATH: str = "synthetic_finance.db"  # Expected location created by the DB generator


def _query_rows(sql: str, params: tuple = ()) -> List[tuple]:
    """Run a SQL query and return all rows as a list of tuples."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _query_single_value(sql: str, params: tuple = ()) -> Optional[int]:
    """Run a query expected to yield exactly one row/one column (integer)."""
    rows = _query_rows(sql, params)
    if not rows:
        return None
    return rows[0][0]

###########################################################################
# Public tools – visible to the agent.
###########################################################################

def get_category_id(category_name: str) -> int:
    """Return the *numeric ID* that corresponds to a given category name.
    Example: get_category_id("route") -> 1
    """
    sql = "SELECT id FROM categories WHERE LOWER(name) = LOWER(?)"
    cid = _query_single_value(sql, (category_name,))
    if cid is None:
        raise ValueError(f"Unknown category '{category_name}'.")
    return cid


def list_core_categories() -> List[str]:
    """Return the names of the *core* track-mile categories that constitute
    the *total track miles* figure.  These are the categories that appeared
    in the public disclosure (route, other main line, passing lines and
    turnouts, switching and classification yard lines).
    """
    sql = """
        SELECT name FROM categories
        WHERE id IN (1, 2, 3, 4)
        ORDER BY id
    """
    return [row[0] for row in _query_rows(sql)]


def get_track_miles(year: int, category_id: int) -> int:
    """Return the *miles* value for a given (year, category_id) pair.
    Example: get_track_miles(2013, 1) -> 31838
    """
    sql = (
        "SELECT miles FROM track_miles "
        "WHERE year = ? AND category_id = ?"
    )
    miles = _query_single_value(sql, (year, category_id))
    if miles is None:
        raise ValueError(
            f"No track-mile data for year {year}, category_id {category_id}."
        )
    return miles


def get_route_miles(year: int) -> int:
    """Shortcut: return the *route miles* for the specified year."""
    cid = get_category_id("route")
    return get_track_miles(year, cid)


def get_distractor_categories() -> List[str]:
    """Return names of categories that are *not* part of the core set.
    These exist to mislead overly greedy reasoning chains.
    """
    sql = "SELECT name FROM categories WHERE id NOT IN (1,2,3,4) ORDER BY id"
    return [row[0] for row in _query_rows(sql)]


def sum_miles_for_categories(year: int, category_ids: List[int]) -> int:
    """Aggregate the miles for *year* across the supplied category IDs.
    This is useful to re-construct the *total track miles* figure because we
    purposely did *not* store a dedicated row for it in the augmented DB.
    """
    if not category_ids:
        raise ValueError("category_ids list must not be empty")
    placeholders = ",".join(["?"] * len(category_ids))
    sql = (
        f"SELECT SUM(miles) FROM track_miles "
        f"WHERE year = ? AND category_id IN ({placeholders})"
    )
    total = _query_single_value(sql, (year, *category_ids))
    if total is None:
        raise ValueError("Aggregation yielded no result – check input values.")
    return total


def compute_percentage(part: int, whole: int, decimals: int = 1) -> str:
    """Return `part/whole` formatted as a percentage string with *decimals*
    decimal places, e.g. compute_percentage(1, 3) -> "33.3%".
    """
    if whole == 0:
        raise ValueError("Argument 'whole' must not be 0")
    pct = part / whole * 100
    fmt = f"{{pct:.{decimals}f}}%"
    return fmt.format(pct=pct)

# -------------------------------------------------------------------------
# Distractor / noise tools – do **not** help with the main question, but an
# incautious agent might explore them.
# -------------------------------------------------------------------------

def get_headquarters_employee_count(year: int) -> int:
    """Return the number of employees located at headquarters in *year*.
    Completely unrelated to the mileage question."""
    sql = "SELECT headquarters_employees FROM employee_stats WHERE year = ?"
    count = _query_single_value(sql, (year,))
    if count is None:
        raise ValueError(f"No HQ employee data for year {year}.")
    return count


def get_field_employee_count(year: int) -> int:
    """Return the number of field employees in *year*. Another distractor."""
    sql = "SELECT field_employees FROM employee_stats WHERE year = ?"
    count = _query_single_value(sql, (year,))
    if count is None:
        raise ValueError(f"No field employee data for year {year}.")
    return count
