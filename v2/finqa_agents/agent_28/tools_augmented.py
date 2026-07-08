"""tools_augmented.py

Extended toolset for interacting with the *augmented* synthetic finance
SQLite database produced by `synthetic_db_generator_augmented.py`.

Every function acts as an abstraction over the underlying SQL so that an
agent must combine several calls (multi-hop) to arrive at the final
answer.  No function exposes raw SQL or direct table scans – instead the
API is intentionally granular.
"""

from typing import List, Optional
import sqlite3

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    """Return a **read-only** connection to the SQLite DB using the URI mode."""
    # Using the URI read-only mode so that the tools cannot accidentally
    # modify the database.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Location-level utilities
# ---------------------------------------------------------------------------

def list_all_states() -> List[str]:
    """Return the list of distinct U.S. states that have at least one facility."""
    with _get_connection() as conn:
        rows = conn.execute("SELECT DISTINCT state FROM locations ORDER BY state").fetchall()
    return [row[0] for row in rows]


def get_location_ids_by_state(state: str) -> List[int]:
    """Given a state name (case-insensitive), return the IDs of all facilities there."""
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT id FROM locations WHERE lower(state)=lower(?) ORDER BY id",
            (state,),
        ).fetchall()
    return [row[0] for row in rows]


def get_facility_type(location_id: int) -> Optional[str]:
    """Return the facility type (e.g. distribution center) for a given location ID."""
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT facility_type FROM locations WHERE id=?", (location_id,)
        ).fetchone()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Bond-level utilities
# ---------------------------------------------------------------------------

def get_bond_ids_by_location(location_id: int) -> List[int]:
    """Return the IDs of all bonds associated with a specific location."""
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT id FROM bonds WHERE location_id=? ORDER BY id", (location_id,)
        ).fetchall()
    return [row[0] for row in rows]


def get_bond_name(bond_id: int) -> Optional[str]:
    """Return the descriptive name of a bond, given its ID."""
    with _get_connection() as conn:
        row = conn.execute("SELECT bond_name FROM bonds WHERE id=?", (bond_id,)).fetchone()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Financial-metric utilities
# ---------------------------------------------------------------------------

def list_metrics_for_bond(bond_id: int) -> List[str]:
    """Return all metric names that exist for a given bond (e.g., authorised, drawn, yield)."""
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT DISTINCT metric FROM bond_financials WHERE bond_id=? ORDER BY metric",
            (bond_id,),
        ).fetchall()
    return [row[0] for row in rows]


def get_metric_amount_for_bond(bond_id: int, metric: str) -> Optional[float]:
    """Retrieve the amount in millions of USD for the specified metric of a bond.

    Parameters
    ----------
    bond_id: int
        Identifier of the bond in question.
    metric: str
        Name of the metric (case-insensitive), e.g. "authorized", "drawn", "yield".
    """
    with _get_connection() as conn:
        row = conn.execute(
            """
            SELECT amount_million
            FROM bond_financials
            WHERE bond_id=? AND lower(metric)=lower(?)
            """,
            (bond_id, metric),
        ).fetchone()
    return row[0] if row else None
