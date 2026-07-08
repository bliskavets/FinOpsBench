import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # default path; test harness may overwrite by monkey-patching sqlite3 if needed


def _get_connection():
    """Return a sqlite3 connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)


# -------------------------- TOOLS FOR THE AGENT -------------------------- #

def list_current_asset_names() -> List[str]:
    """
    Return a list with the names of all items that are classified as current
    assets for Metropolitan in the synthetic database.

    Example return value:
        ["cash and cash equivalents", "receivables net", "other current assets"]
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT asset_name FROM metropolitan_assets
            WHERE asset_type = 'current_asset'
            """
        )
        names = [row[0] for row in cur.fetchall()]
    finally:
        conn.close()
    return names


def get_asset_amount_millions(asset_name: str) -> Union[int, float]:
    """
    Given the *exact* asset_name (case insensitive), return the corresponding
    amount in millions of USD.

    If the asset is not found, raises a ValueError.
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT amount_millions FROM metropolitan_assets
            WHERE lower(asset_name) = lower(?)
            LIMIT 1
            """,
            (asset_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Asset '{asset_name}' not found in database.")
        amount = row[0]
    finally:
        conn.close()
    return amount


__all__ = [
    "list_current_asset_names",
    "get_asset_amount_millions",
]