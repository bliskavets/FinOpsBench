import sqlite3
from pathlib import Path
from typing import List, Dict

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helper: obtain **read-only** connection
# ---------------------------------------------------------------------------

def _get_ro_connection():
    """Return a read–only sqlite3 connection to the augmented synthetic DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Augmented database file 'synthetic_finance.db' not found. "
            "Run synthetic_db_generator_augmented.py first."
        )
    # URI trick to open read-only
    return sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# 1. Segment-level utilities
# ---------------------------------------------------------------------------

def get_all_segment_names() -> List[str]:
    """Return a list with the names of every business segment in the DB."""
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT name FROM segments ORDER BY name")
        return [row[0] for row in cur.fetchall()]

def get_segment_id_by_name(segment_name: str) -> int:
    """Translate a human-readable segment name → its internal ID (case-insensitive)."""
    with _get_ro_connection() as conn:
        cur = conn.execute(
            "SELECT id FROM segments WHERE lower(name)=lower(?)",
            (segment_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Segment '{segment_name}' not found.")
        return int(row[0])

# ---------------------------------------------------------------------------
# 2. Financial metric fetcher (EAV table)
# ---------------------------------------------------------------------------

def get_financial_metric_value(segment_id: int, year: int, metric: str) -> float:
    """Retrieve a numeric value for a given (segment, year, metric) triple.

    Examples of metric: "net_sales", "operating_earnings", …"""
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT value
            FROM segment_financials
            WHERE segment_id=? AND year=? AND metric=?
            """,
            (segment_id, year, metric),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Metric '{metric}' for segment_id={segment_id} in {year} not found."
            )
        return float(row[0])

# ---------------------------------------------------------------------------
# 3. Snapshot utilities for consolidated-share information
# ---------------------------------------------------------------------------

def get_share_snapshot_id(year: int) -> int:
    """Return the primary-key ID of the share snapshot corresponding to `year`."""
    with _get_ro_connection() as conn:
        cur = conn.execute(
            "SELECT id FROM share_snapshots WHERE year=?",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No snapshot stored for fiscal year {year}.")
        return int(row[0])

def get_segment_share_percent_from_snapshot(snapshot_id: int, segment_id: int) -> float:
    """Given a snapshot row + segment, return the share_percent (float)."""
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT share_percent
            FROM share_details
            WHERE snapshot_id=? AND segment_id=?
            """,
            (snapshot_id, segment_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Share percent not recorded for segment_id={segment_id} in snapshot_id={snapshot_id}."
            )
        return float(row[0])

# ---------------------------------------------------------------------------
# 4. Region-level utilities (mostly noise – not needed for the correct plan)
# ---------------------------------------------------------------------------

def list_regions() -> List[str]:
    """Return the set of geographical regions recognised in the DB."""
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT name FROM regions ORDER BY name")
        return [row[0] for row in cur.fetchall()]

def get_region_sales(segment_id: int, year: int, region_name: str) -> float:
    """Fetch net sales (millions) of a segment within a specific region & year."""
    with _get_ro_connection() as conn:
        cur = conn.execute(
            "SELECT id FROM regions WHERE lower(name)=lower(?)", (region_name,)
        )
        r = cur.fetchone()
        if r is None:
            raise ValueError(f"Region '{region_name}' not found.")
        region_id = r[0]

        cur = conn.execute(
            """
            SELECT net_sales_millions
            FROM region_sales
            WHERE segment_id=? AND year=? AND region_id=?
            """,
            (segment_id, year, region_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No regional sales for segment_id={segment_id}, year={year}, region='{region_name}'."
            )
        return float(row[0])

# ---------------------------------------------------------------------------
# 5. Computation helper (same as in base tools but re-exported here)
# ---------------------------------------------------------------------------

def compute_consolidated_sales_millions(segment_sales_millions: float, share_percent: float) -> float:
    """Compute consolidated net sales (millions) given segment_sales & share%.

    consolidated = segment_sales / (share_percent / 100)
    """
    if share_percent == 0:
        raise ValueError("share_percent cannot be 0.")
    return segment_sales_millions / (share_percent / 100.0)
