import sqlite3
from typing import List, Dict, Any

# Path to the SQLite DB that `synthetic_db_generator.py` creates.
DB_PATH = "synthetic_finance.db"

#############################
# Tool: find_asset_ids_by_keywords
#############################

def find_asset_ids_by_keywords(keywords: List[str]) -> List[int]:
    """
    Search the asset_interests table for asset names that contain *all* of the
    provided keywords (case-insensitive).

    Parameters
    ----------
    keywords : List[str]
        A list of keywords.  The asset_name field must contain **every** keyword
        (in any order, case-insensitive) to be considered a match.

    Returns
    -------
    List[int]
        A list of asset IDs that satisfy the keyword filter.  The list may be
        empty if no assets match.
    """
    if not keywords:
        return []

    # Build SQL WHERE clause that enforces every keyword appears in asset_name.
    where_clauses = " AND ".join(["LOWER(asset_name) LIKE ?" for _ in keywords])
    like_args = [f"%{kw.lower()}%" for kw in keywords]

    query = f"""
        SELECT id FROM asset_interests
        WHERE {where_clauses};
    """

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, like_args)
        rows = cur.fetchall()
    finally:
        conn.close()

    return [row[0] for row in rows]

#############################
# Tool: get_interest_percentage_for_asset
#############################

def get_interest_percentage_for_asset(asset_id: int) -> int:
    """
    Given an asset ID (primary key in asset_interests), return the integer value
    of our interest percentage.

    Parameters
    ----------
    asset_id : int
        Primary key of the asset.

    Returns
    -------
    int
        Interest percentage (whole number).  Raises ValueError if the asset is
        not found.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT interest_percentage FROM asset_interests WHERE id = ?;",
            (asset_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Asset with id {asset_id} not found in database.")
        return row[0]
    finally:
        conn.close()

#############################
# Tool: get_asset_details
#############################

def get_asset_details(asset_id: int) -> Dict[str, Any]:
    """
    Fetch full details (all columns) for a given asset ID.  Useful for
    double-checking asset attributes such as name and location.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, asset_name, location, interest_percentage FROM asset_interests WHERE id = ?;",
            (asset_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Asset with id {asset_id} not found in database.")
        keys = ["id", "asset_name", "location", "interest_percentage"]
        return dict(zip(keys, row))
    finally:
        conn.close()