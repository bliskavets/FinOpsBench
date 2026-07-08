"""tools_augmented.py

Toolset for the AUGMENTED synthetic finance database.
All helper functions here are meant to be imported and potentially invoked
by an autonomous agent.  They provide *abstracted* access – no SQL knowledge
is required by (or exposed to) the agent.  Multiple hops are required to
assemble the numbers necessary for answering the target question.
"""

from pathlib import Path
import sqlite3
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent via __all__)
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _open_conn():
    return sqlite3.connect(_DB_PATH)


def _fetchall(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = _open_conn()
    try:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()


def _fetchone(query: str, params: tuple = ()) -> Optional[sqlite3.Row]:
    conn = _open_conn()
    try:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row
    finally:
        conn.close()

# ---------------------------------------------------------------------------
#                   TOOLS AVAILABLE TO THE AGENT
# ---------------------------------------------------------------------------

def list_asset_ids_by_year_and_type(year: int, asset_type: str) -> List[int]:
    """
    Retrieve *all* asset IDs that match a given year and asset_type.

    Example usage (pseudocode):
        fc_ids = list_asset_ids_by_year_and_type(2008, "foreign_currency_net_assets")

    Returns:
        List of integer IDs (may be empty if no match).
    """
    rows = _fetchall(
        """
        SELECT asset_id FROM assets
        WHERE year = ? AND asset_type = ?
        ORDER BY asset_id
        """,
        (year, asset_type),
    )
    return [int(r["asset_id"]) for r in rows]


def get_asset_valuation(asset_id: int) -> float:
    """
    Fetch the valuation (in millions of USD) for a single asset.

    Args:
        asset_id: Primary-key identifier of the asset.

    Returns:
        Valuation in millions (float).

    Raises:
        ValueError if the asset_id is unknown or has no valuation.
    """
    row = _fetchone(
        """
        SELECT valuation_millions
        FROM asset_valuations
        WHERE asset_id = ?
        """,
        (asset_id,),
    )
    if row is None:
        raise ValueError(f"No valuation found for asset_id={asset_id}.")
    return float(row["valuation_millions"])


def get_asset_metric(asset_id: int, metric_name: str) -> float:
    """
    Fetch a numeric metric (e.g., "percentage_of_total") attached to an asset.

    Args:
        asset_id: The asset's identifier.
        metric_name: The metric label.

    Returns:
        Metric value as float.

    Raises:
        ValueError if metric is missing.
    """
    row = _fetchone(
        """
        SELECT metric_value
        FROM asset_metrics
        WHERE asset_id = ? AND metric_name = ?
        """,
        (asset_id, metric_name),
    )
    if row is None:
        raise ValueError(
            f"Metric '{metric_name}' not found for asset_id={asset_id}."
        )
    return float(row["metric_value"])

# ------------- Distractor / supplementary utilities -----------------------

def list_asset_types_for_year(year: int) -> List[str]:
    """
    Return *distinct* asset_type strings present for a given year.
    Provided as extra information; not directly necessary to compute the
    requested answer but may help an agent explore.
    """
    rows = _fetchall(
        """
        SELECT DISTINCT asset_type FROM assets WHERE year = ? ORDER BY asset_type
        """,
        (year,),
    )
    return [str(r["asset_type"]) for r in rows]


def get_all_metrics_for_asset(asset_id: int) -> Dict[str, float]:
    """
    Fetch *all* metrics for a given asset as a name/value dictionary.  Useful
    for exploration but returns additional noise the agent must filter out.
    """
    rows = _fetchall(
        """
        SELECT metric_name, metric_value
        FROM asset_metrics
        WHERE asset_id = ?
        """,
        (asset_id,),
    )
    return {str(r["metric_name"]): float(r["metric_value"]) for r in rows}

# ---------------------------------------------------------------------------
# Expose only the intended tools
# ---------------------------------------------------------------------------
__all__ = [
    "list_asset_ids_by_year_and_type",
    "get_asset_valuation",
    "get_asset_metric",
    # supplementary tools
    "list_asset_types_for_year",
    "get_all_metrics_for_asset",
]
