import sqlite3
from typing import List

# Path to the augmented database that synthetic_db_generator_augmented.py
# produces.  All tools share this constant so that the evaluation harness can
# relocate the file if necessary via symlinks or environment tricks.
DB_PATH = "synthetic_finance.db"


###############################################################################
# Internal helpers
###############################################################################

def _connect() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the finance DB."""
    # SQLite does not have an officially documented read-only mode that is
    # portable across all versions.  For the purposes of this evaluation the
    # agent is never given write capabilities, so a regular connection is
    # sufficient.
    return sqlite3.connect(DB_PATH)


def _fetch_all(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    """Utility wrapper that executes *query* and returns all rows."""
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

###############################################################################
# Public tools – these are the ONLY means through which the agent can obtain
# information stored inside the database.  They purposefully expose data in
# relatively small chunks so that answering the question requires multiple
# interactions / hops.
###############################################################################


def list_regions() -> List[str]:
    """Return the names of all regions that exist in the database."""
    rows = _fetch_all("SELECT name FROM regions ORDER BY name;")
    return [r["name"] for r in rows]


def list_years_with_deployments_for_region(region: str) -> List[int]:
    """Return the distinct years in which *region* had at least one ship."""
    rows = _fetch_all(
        """
        SELECT DISTINCT d.year
        FROM ship_deployments d
        JOIN regions r ON r.id = d.region_id
        WHERE r.name = ?
        ORDER BY d.year;
        """,
        (region,),
    )
    return [r["year"] for r in rows]


def get_ships_deployed(region: str, year: int) -> List[str]:
    """Return a list of ship *names* that were deployed in *region* in *year*."""
    rows = _fetch_all(
        """
        SELECT s.name
        FROM ship_deployments d
        JOIN regions r ON r.id = d.region_id
        JOIN ships   s ON s.id = d.ship_id
        WHERE r.name = ? AND d.year = ?
        ORDER BY s.name;
        """,
        (region, year),
    )
    return [r["name"] for r in rows]


def get_ship_berth_capacity(ship_name: str) -> int:
    """Return the *design berth capacity* of *ship_name*.

    The value is static (does not change by year).  If the ship does not exist
    a ValueError is raised.
    """
    rows = _fetch_all("SELECT berth_capacity FROM ships WHERE name = ?;", (ship_name,))
    if not rows:
        raise ValueError(f"Ship '{ship_name}' not found in database.")
    return rows[0]["berth_capacity"]


def calculate_percentage_increase(initial_value: int, final_value: int) -> int:
    """Return the percentage increase from *initial_value* to *final_value*.

    The result is *rounded* to the nearest integer to match the report's style.
    A ValueError is raised when *initial_value* equals zero in order to avoid
    division-by-zero mistakes.
    """
    if initial_value == 0:
        raise ValueError("initial_value must be non-zero for percentage calculation.")
    pct = (final_value - initial_value) / initial_value * 100
    return round(pct)