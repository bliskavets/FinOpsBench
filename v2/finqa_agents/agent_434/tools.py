import sqlite3
from pathlib import Path
from typing import Dict, List

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a new SQLite connection to the synthetic finance database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file {DB_PATH} not found. Run synthetic_db_generator.py first."
        )
    return sqlite3.connect(DB_PATH)


def _acquisition_id_from_name(con: sqlite3.Connection, acquisition_name: str) -> int:
    cur = con.cursor()
    cur.execute(
        "SELECT id FROM acquisitions WHERE LOWER(name) = LOWER(?) LIMIT 1;",
        (acquisition_name.strip(),),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Acquisition '{acquisition_name}' not found in database")
    return int(row[0])


# ---------------------------------------------------------------------------
# Publicly exposed tools
# ---------------------------------------------------------------------------

def fetch_allocation_breakdown(acquisition_name: str) -> Dict[str, float]:
    """Return a mapping of asset type -> amount for the given acquisition.

    Example:
        >>> fetch_allocation_breakdown("GPAP Philippines")
        {
            "goodwill": 6286.0,
            "customer-related intangible assets": 3248.0,
            ...
        }
    """
    con = _get_connection()
    try:
        acq_id = _acquisition_id_from_name(con, acquisition_name)
        cur = con.cursor()
        cur.execute(
            """
            SELECT asset_type, amount
            FROM purchase_price_allocations
            WHERE acquisition_id = ?;
            """,
            (acq_id,),
        )
        rows = cur.fetchall()
        return {asset_type.lower(): float(amount) for asset_type, amount in rows}
    finally:
        con.close()


def get_tangible_asset_value(acquisition_name: str) -> float:
    """Return the total value of tangible assets purchased in the acquisition.

    The current schema considers the asset type 'property and equipment' as the
    tangible component of the purchase-price allocation.
    """
    breakdown = fetch_allocation_breakdown(acquisition_name)
    # You could extend this list if additional tangible asset types appear.
    tangible_keys = ["property and equipment"]
    value = sum(breakdown.get(k, 0.0) for k in tangible_keys)
    return value


def get_total_assets_value(acquisition_name: str) -> float:
    """Return the 'total assets acquired' amount for the acquisition."""
    breakdown = fetch_allocation_breakdown(acquisition_name)
    if "total assets acquired" not in breakdown:
        raise ValueError("'total assets acquired' entry missing for acquisition")
    return breakdown["total assets acquired"]


# For easier tool discovery when using reflection-based agent frameworks
__all__: List[str] = [
    "fetch_allocation_breakdown",
    "get_tangible_asset_value",
    "get_total_assets_value",
]