import sqlite3
from typing import List, Tuple, Dict

"""
Augmented Tools – higher-level, human-readable helpers that sit on top of the
augmented SQLite database created by `synthetic_db_generator_augmented.py`.
Each function is designed as an *atomic* piece of knowledge the agent can
combine with others to solve the overall task.
"""

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helper
###############################################################################

def _query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query against the database and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

###############################################################################
# Public tools exposed to the agent
###############################################################################

# 1 ─────────────────────────────────────────────────────────────────────────────

def list_acquisitions() -> List[Tuple[int, str, str]]:
    """Return every acquisition as a tuple: (id, target_name, acquisition_date)."""
    rows = _query(
        """
        SELECT id, target_name, acquisition_date
        FROM acquisitions
        ORDER BY acquisition_date
        """,
    )
    return [(int(r[0]), str(r[1]), str(r[2])) for r in rows]


# 2 ─────────────────────────────────────────────────────────────────────────────

def get_acquisition_id_by_target(target_name: str) -> int:
    """Return the internal ID of an acquisition, searched case-insensitively by its target_name."""
    rows = _query(
        """
        SELECT id FROM acquisitions WHERE LOWER(target_name) = LOWER(?)
        """,
        (target_name,),
    )
    if not rows:
        raise ValueError(f"No acquisition found for target '{target_name}'.")
    return int(rows[0][0])


# 3 ─────────────────────────────────────────────────────────────────────────────

def list_asset_line_items(acquisition_id: int, include_negatives: bool = True) -> List[Tuple[str, float]]:
    """Return all asset line-items for one acquisition.

    Parameters
    ----------
    acquisition_id : int
        Primary-key id from the acquisitions table.
    include_negatives : bool, default True
        When False, only positive-valued rows (assets) are returned – negative
        liabilities are filtered out.  This promotes a *two-hop* path: the
        agent can first retrieve *all* assets and then decide whether to keep
        only positives via another tool, or directly request positive-only
        rows by setting this flag.
    """
    if include_negatives:
        cond = ""
    else:
        cond = "AND amount_thousands > 0"
    rows = _query(
        f"""
        SELECT asset_name, amount_thousands
        FROM acquisition_assets
        WHERE acquisition_id = ? {cond}
        """,
        (acquisition_id,),
    )
    return [(str(r[0]), float(r[1])) for r in rows]


# 4 ─────────────────────────────────────────────────────────────────────────────

def get_asset_amount_for_acquisition(acquisition_id: int, asset_name: str) -> float:
    """Return the numeric amount (in thousands) for *one* line-item inside a given acquisition."""
    rows = _query(
        """
        SELECT amount_thousands
        FROM acquisition_assets
        WHERE acquisition_id = ? AND LOWER(asset_name) = LOWER(?)
        """,
        (acquisition_id, asset_name),
    )
    if not rows:
        raise ValueError(
            f"Asset '{asset_name}' not found for acquisition id {acquisition_id}."
        )
    return float(rows[0][0])


# 5 ─────────────────────────────────────────────────────────────────────────────

def filter_positive_assets(asset_items: List[Tuple[str, float]]) -> List[Tuple[str, float]]:
    """Utility to keep only positive-valued rows from a list returned by `list_asset_line_items`."""
    return [(name, amt) for name, amt in asset_items if amt > 0]


# 6 ─────────────────────────────────────────────────────────────────────────────

def sum_amounts(values: List[float]) -> float:
    """Return the arithmetic sum of a list of floats."""
    return float(sum(values))


# 7 ─────────────────────────────────────────────────────────────────────────────

def calculate_percentage(part: float, total: float, precision: int = 2) -> str:
    """Return a formatted percentage string (e.g., '5.38%')."""
    if total == 0:
        raise ValueError("Total cannot be zero when calculating a percentage.")
    pct = (part / total) * 100
    return f"{pct:.{precision}f}%"
