import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""
Augmented tool-layer on top of the *augmented* synthetic_finance.db.
Each public function is a *tool* that an agent can invoke during
reasoning.  The agent is **not** allowed raw SQL access; instead these
functions form the approved API surface.

Design goals for the tool-set:
1.  Multi-hop access – the sought answer (tangible-asset percentage)
    should require at least two separate tool invocations.
2.  Mild noise – several tools expose information that is *irrelevant*
    for the final answer so that agents need to select the right path.
3.  Human-readable naming & rich docstrings to support reflection-based
    agents.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a fresh SQLite connection to the synthetic DB (foreign keys ON)."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file {DB_PATH} not found. Run synthetic_db_generator_augmented.py first."
        )
    con = sqlite3.connect(str(DB_PATH))
    con.execute("PRAGMA foreign_keys = ON;")
    return con


def _lookup_acquisition_id(con: sqlite3.Connection, acquisition_name: str) -> int:
    cur = con.cursor()
    cur.execute(
        "SELECT id FROM acquisitions WHERE LOWER(name) = LOWER(?) LIMIT 1;",
        (acquisition_name.strip(),),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Acquisition '{acquisition_name}' not found in DB")
    return int(row[0])


def _lookup_tangible_asset_ids(con: sqlite3.Connection, tangible_flag: int) -> List[int]:
    """Return list of asset IDs whose category.tangible_flag == tangible_flag."""
    cur = con.cursor()
    cur.execute(
        """
        SELECT a.id
        FROM assets a
        JOIN asset_categories c ON a.category_id = c.id
        WHERE c.tangible_flag = ?;
        """,
        (tangible_flag,),
    )
    return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_acquisitions() -> List[str]:
    """Return the names of all acquisitions in the database (sorted A-Z).
    Useful as an exploration helper but NOT directly needed for the task.
    """
    con = _get_connection()
    try:
        cur = con.cursor()
        cur.execute("SELECT name FROM acquisitions ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        con.close()


def get_acquisition_region(acquisition_name: str) -> str:
    """Return the geographical region for the given acquisition."""
    con = _get_connection()
    try:
        cur = con.cursor()
        cur.execute(
            """
            SELECT r.name
            FROM acquisitions a
            JOIN regions r ON a.region_id = r.id
            WHERE LOWER(a.name) = LOWER(?) LIMIT 1;
            """,
            (acquisition_name.strip(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Region not found for acquisition – data issue")
        return row[0]
    finally:
        con.close()


def get_asset_breakdown(acquisition_name: str) -> Dict[str, float]:
    """Return mapping {asset_name -> amount} for *all* asset lines of an acquisition."""
    con = _get_connection()
    try:
        acq_id = _lookup_acquisition_id(con, acquisition_name)
        cur = con.cursor()
        cur.execute(
            """
            SELECT a.name, aa.amount
            FROM acquisition_asset_allocations aa
            JOIN assets a ON aa.asset_id = a.id
            WHERE aa.acquisition_id = ?;
            """,
            (acq_id,),
        )
        rows = cur.fetchall()
        return {name.lower(): float(amount) for name, amount in rows}
    finally:
        con.close()


def get_assets_by_category(
    acquisition_name: str, *, category_name: str
) -> Dict[str, float]:
    """Return asset-to-amount mapping filtered by *asset category* (tangible/intangible).

    Example usage (tangible assets only):
        >>> get_assets_by_category("GPAP Philippines", category_name="Tangible")
        {"property and equipment": 300.0}
    """
    con = _get_connection()
    try:
        acq_id = _lookup_acquisition_id(con, acquisition_name)

        cur = con.cursor()
        cur.execute(
            """
            SELECT a.name, aa.amount
            FROM acquisition_asset_allocations aa
            JOIN assets a           ON aa.asset_id = a.id
            JOIN asset_categories c ON a.category_id = c.id
            WHERE aa.acquisition_id = ?
              AND LOWER(c.name) = LOWER(?);
            """,
            (acq_id, category_name.strip()),
        )
        return {name.lower(): float(amount) for name, amount in cur.fetchall()}
    finally:
        con.close()


def get_total_amount(asset_amount_mapping: Dict[str, float]) -> float:
    """Utility helper that returns the sum of values in a mapping {key -> amount}."""
    return float(sum(asset_amount_mapping.values()))


# ---- Convenience wrappers specialised for the *task* -----------------------

def get_tangible_asset_value(acquisition_name: str) -> float:
    """Return the *aggregate* amount of tangible assets for an acquisition."""
    tangibles = get_assets_by_category(acquisition_name, category_name="Tangible")
    return get_total_amount(tangibles)


def get_total_assets_value(acquisition_name: str) -> float:
    """Return the amount recorded under the line 'total assets acquired'."""
    breakdown = get_asset_breakdown(acquisition_name)
    key = "total assets acquired"
    if key not in breakdown:
        raise ValueError(f"'{key}' line missing for acquisition {acquisition_name}")
    return breakdown[key]


# ---------------------------------------------------------------------------
# Exports – keeping this explicit helps reflection-based agents enumerate
# available tools via `__all__` or `dir()` without tripping over internals.
# ---------------------------------------------------------------------------

__all__: List[str] = [
    # Exploration / decoy helpers
    "list_acquisitions",
    "get_acquisition_region",
    # Core task helpers
    "get_asset_breakdown",
    "get_assets_by_category",
    "get_total_amount",
    "get_tangible_asset_value",
    "get_total_assets_value",
]