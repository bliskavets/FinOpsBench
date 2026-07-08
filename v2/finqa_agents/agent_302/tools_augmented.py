import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
# IMPORTANT: the path must match the one used by `synthetic_db_generator_augmented.py`.
DATABASE_FILE = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Return *all* rows for *query* as a list of tuples."""
    conn = sqlite3.connect(DATABASE_FILE)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: tuple = ()) -> Optional[tuple]:
    """Return the *first* row for *query* or ``None`` if there is no result."""
    conn = sqlite3.connect(DATABASE_FILE)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


# ---------------------------------------------------------------------------
# TOOLS AVAILABLE TO THE AGENT
# ---------------------------------------------------------------------------


def list_continents() -> List[str]:
    """Return the names of all continents present in the data set."""
    rows = _fetchall("SELECT name FROM continents ORDER BY name ASC;")
    return [r[0] for r in rows]


def list_child_regions(parent_name: str) -> List[str]:
    """Return the *direct* child regions of *parent_name* (case-insensitive).

    A *parent* can be either a continent or a higher-level region.  The function
    does *not* traverse recursively—only the immediate children are returned so
    that the agent can perform multi-hop exploration if desired.
    """
    # First, resolve the parent into its "regions.id" (may come from either table)
    row = _fetchone(
        "SELECT id FROM continents WHERE LOWER(name) = LOWER(?)", (parent_name,)
    )
    if row is not None:
        # "parent" is a continent
        parent_id = row[0]
        rows = _fetchall(
            "SELECT name FROM regions WHERE continent_id = ? AND parent_region_id IS NULL ORDER BY name;",
            (parent_id,),
        )
        return [r[0] for r in rows]

    # If not a continent, try resolving as a region name
    row = _fetchone(
        "SELECT id FROM regions WHERE LOWER(name) = LOWER(?)", (parent_name,)
    )
    if row is None:
        raise ValueError(f"Unknown parent region or continent: {parent_name}")

    parent_id = row[0]
    rows = _fetchall(
        "SELECT name FROM regions WHERE parent_region_id = ? ORDER BY name;",
        (parent_id,),
    )
    return [r[0] for r in rows]


def get_wholesale_doors_for_region(region_name: str, as_of_date: str = "2014-03-29") -> int:
    """Return the *wholesale* doors figure for *region_name* at *as_of_date*.

    If multiple records exist (e.g., both an aggregate and a breakdown), the
    function returns the *aggregate* row (i.e., the one whose `parent_region_id`
    is NULL) when available.  This behaviour reduces double-counting risk but
    still leaves room for the agent to explore alternatives.
    """
    # Resolve region ID and whether or not it is top-level
    row = _fetchone(
        "SELECT id, parent_region_id FROM regions WHERE LOWER(name) = LOWER(?)", (region_name,)
    )
    if row is None:
        raise ValueError(f"Region not found: {region_name}")
    region_id, parent_region_id = row

    # Prefer aggregate row (parent is NULL)
    preferred_region_id = region_id if parent_region_id is None else None

    if preferred_region_id is not None:
        row = _fetchone(
            """
            SELECT doors FROM door_statistics
            WHERE region_id = ? AND channel = 'wholesale' AND as_of_date = ?
            """,
            (preferred_region_id, as_of_date),
        )
        if row is not None:
            return int(row[0])

    # Fallback: return the figure for the specified region (even if nested)
    row = _fetchone(
        """
        SELECT doors FROM door_statistics
        WHERE region_id = ? AND channel = 'wholesale' AND as_of_date = ?
        """,
        (region_id, as_of_date),
    )
    if row is None:
        raise ValueError(f"No wholesale doors found for region '{region_name}' on {as_of_date}")
    return int(row[0])


def get_retail_doors_for_region(region_name: str, as_of_date: str = "2014-03-29") -> int:
    """Return the *retail* doors figure for *region_name* at *as_of_date*.

    This tool exists primarily as a distractor because the question concerns
    *wholesale* doors, not retail.
    """
    row = _fetchone(
        """
        SELECT doors FROM door_statistics
        WHERE region_id = (
            SELECT id FROM regions WHERE LOWER(name) = LOWER(?)
        ) AND channel = 'retail' AND as_of_date = ?
        """,
        (region_name, as_of_date),
    )
    if row is None:
        raise ValueError(f"No retail doors found for region '{region_name}' on {as_of_date}")
    return int(row[0])


def get_official_total_wholesale_doors(as_of_date: str = "2014-03-29") -> int:
    """Return the *official* worldwide total wholesale doors figure disclosed by management."""
    row = _fetchone(
        "SELECT value FROM stated_metrics WHERE metric = 'total_wholesale_doors' AND as_of_date = ?;",
        (as_of_date,),
    )
    if row is None:
        raise ValueError(f"Official total not found for {as_of_date}")
    return int(row[0])


def compute_percentage(part: int, whole: int, round_to_whole: bool = True) -> str:
    """Return *part / whole* as a percentage string (e.g., '56%')."""
    if whole == 0:
        raise ValueError("Denominator cannot be zero when computing percentage.")
    pct = part / whole * 100
    pct = round(pct) if round_to_whole else pct
    return f"{int(pct) if round_to_whole else pct:.0f}%" if round_to_whole else f"{pct}%"