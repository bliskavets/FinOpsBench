import sqlite3
from typing import List, Optional

"""
Augmented toolset for interacting with the synthetic_finance.db database that
is built by **synthetic_db_generator_augmented.py**.  The aim is to expose a
higher-granularity API to the agent so that solving the task requires multiple
calls / reasoning hops.  Direct aggregate helpers are intentionally *not*
provided (except for the historical baseline) in order to increase
complexity.
"""

# ---------------------------------------------------------------------------
# Low-level DB helper (singleton connection)
# ---------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"
_conn: Optional[sqlite3.Connection] = None


def _get_conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(_DB_PATH)
    return _conn

# ---------------------------------------------------------------------------
# HISTORICAL DATA TOOLS (simple – still needed for baseline year)
# ---------------------------------------------------------------------------

def get_total_berths_at_year(year: int) -> int:
    """Return the total number of berths available globally at *year*-end."""
    cur = _get_conn().cursor()
    cur.execute("SELECT total_berths FROM fleet_stats WHERE year_end = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No berth record for year {year} in fleet_stats table")
    return row[0]

# ---------------------------------------------------------------------------
# FUTURE CAPACITY – granular access (multi-hop friendly)
# ---------------------------------------------------------------------------

def list_ship_ids_delivered_between(start_year: int, end_year: int) -> List[int]:
    """Return *IDs* of ships that are scheduled for delivery in the inclusive
    year range provided.  The calling agent can subsequently look up detailed
    information on each ship via :pyfunc:`get_ship_capacity_by_id`.
    """
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT id FROM ship_deliveries
        WHERE delivery_year BETWEEN ? AND ?
        ORDER BY delivery_year, id;
        """,
        (start_year, end_year),
    )
    return [row[0] for row in cur.fetchall()]


def get_ship_capacity_by_id(ship_id: int) -> int:
    """Return the *additional* berths contributed by the ship with the given ID."""
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT additional_berths FROM ship_deliveries WHERE id = ?;", (ship_id,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Ship with ID {ship_id} not found in ship_deliveries")
    return row[0]

# ---------------------------------------------------------------------------
# DISTRACTOR TOOLS – could lead agent astray
# ---------------------------------------------------------------------------

def list_scrapped_ship_ids_between(start_year: int, end_year: int) -> List[int]:
    """IDs of ships scrapped in the period (not required for the calculation)."""
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT id FROM ship_scrappings
        WHERE scrap_year BETWEEN ? AND ?
        ORDER BY scrap_year, id;
        """,
        (start_year, end_year),
    )
    return [row[0] for row in cur.fetchall()]


def get_removed_berths_by_scrap_id(scrap_id: int) -> int:
    """Return the number of berths removed from the fleet due to a scrapping."""
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT berths_removed FROM ship_scrappings WHERE id = ?;", (scrap_id,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Scrap record {scrap_id} does not exist")
    return row[0]


def get_parent_company(company: str) -> str:
    """Return the name of the immediate parent company for *company* (noise)."""
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT parent_company FROM company_ownership WHERE company_name = ?;",
        (company,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"{company} not found in company_ownership table")
    return row[0]

# ---------------------------------------------------------------------------
# Bundle tools for easy registration with an LLM agent
# ---------------------------------------------------------------------------
TOOLS = [
    get_total_berths_at_year,
    list_ship_ids_delivered_between,
    get_ship_capacity_by_id,
    list_scrapped_ship_ids_between,          # distractor
    get_removed_berths_by_scrap_id,         # distractor
    get_parent_company,                     # distractor
]
