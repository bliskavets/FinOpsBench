import sqlite3
from typing import List, Dict, Any, Optional

"""
Extended Toolset for Augmented Finance Environment
==================================================
Each function below is meant to serve as a *tool* callable by an agentic LLM.
All functions hide raw SQL away from the model and expose only task-oriented
operations.  The design purposefully decomposes the retrieval path into
several hops so that the agent needs to compose tools:
    1. Locate asset IDs by name keywords (assets table).
    2. Optionally narrow the list by geographic region (locations table).
    3. Inspect ownership information and extract the interest percentage that
       "Our Corporation" holds (ownerships table).

The database file is the one produced by `synthetic_db_generator_augmented.py`.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Asset-name search helpers
# ---------------------------------------------------------------------------

def find_asset_ids_by_name_keywords(keywords: List[str]) -> List[int]:
    """Return asset_id values whose *asset_name* contains **all** keywords.

    Parameters
    ----------
    keywords : List[str]
        List of terms; each term must appear (case-insensitive, any order) in
        the *asset_name* column for a row to match.

    Returns
    -------
    List[int]
        Ordered list of matching asset_id integers. May be empty.
    """

    if not keywords:
        return []

    where = " AND ".join(["LOWER(asset_name) LIKE ?" for _ in keywords])
    args = [f"%{kw.lower()}%" for kw in keywords]

    query = f"SELECT asset_id FROM assets WHERE {where};"

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, args)
        rows = cur.fetchall()
    finally:
        conn.close()

    return [row[0] for row in rows]

# ---------------------------------------------------------------------------
# Location helpers
# ---------------------------------------------------------------------------

def get_locations_for_asset(asset_id: int) -> List[Dict[str, Any]]:
    """Retrieve every location row associated with *asset_id*.

    Returns a list (can be length >1 if an asset spans multiple locations).
    Each element is a dict with keys: location_id, region, province_state,
    country.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT location_id, region, province_state, country
            FROM locations
            WHERE asset_id = ?;
            """,
            (asset_id,),
        )
        rows = cur.fetchall()
    finally:
        conn.close()

    keys = ["location_id", "region", "province_state", "country"]
    return [dict(zip(keys, row)) for row in rows]


def filter_asset_ids_by_region(asset_ids: List[int], region_keyword: str) -> List[int]:
    """Given a list of *asset_ids*, keep only those whose region contains the
    supplied *region_keyword* (case-insensitive).
    """
    if not asset_ids:
        return []

    placeholder = ",".join(["?" for _ in asset_ids])
    kw = f"%{region_keyword.lower()}%"
    query = f"""
        SELECT DISTINCT asset_id
        FROM locations
        WHERE asset_id IN ({placeholder}) AND LOWER(region) LIKE ?;
    """

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, (*asset_ids, kw))
        rows = cur.fetchall()
    finally:
        conn.close()

    return [row[0] for row in rows]

# ---------------------------------------------------------------------------
# Ownership helpers
# ---------------------------------------------------------------------------

def list_ownership_records(asset_id: int) -> List[Dict[str, Any]]:
    """Return *all* ownership rows for an asset as a list of dicts.
    Keys: ownership_id, company_name, ownership_role, interest_pct
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ownership_id, company_name, ownership_role, interest_pct
            FROM ownerships
            WHERE asset_id = ?;
            """,
            (asset_id,),
        )
        rows = cur.fetchall()
    finally:
        conn.close()

    keys = ["ownership_id", "company_name", "ownership_role", "interest_pct"]
    return [dict(zip(keys, row)) for row in rows]


def get_company_interest_percentage(asset_id: int, company_name: str) -> Optional[int]:
    """Return the integer *interest_pct* for *company_name* in *asset_id*.

    Returns None if the company does not own a stake in that asset.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT interest_pct
            FROM ownerships
            WHERE asset_id = ? AND LOWER(company_name) = ?;
            """,
            (asset_id, company_name.lower()),
        )
        row = cur.fetchone()
    finally:
        conn.close()

    return row[0] if row else None

# ---------------------------------------------------------------------------
# Additional (distractor) helpers – not required to solve the task but available
# ---------------------------------------------------------------------------

def list_company_asset_ids(company_name: str) -> List[int]:
    """Return asset_ids where *company_name* has *any* ownership stake."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT asset_id FROM ownerships WHERE LOWER(company_name)=?;
            """,
            (company_name.lower(),),
        )
        rows = cur.fetchall()
    finally:
        conn.close()
    return [row[0] for row in rows]


def get_asset_category(asset_id: int) -> str:
    """Return the asset_category string stored in *assets* for *asset_id*."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT asset_category FROM assets WHERE asset_id=?;", (asset_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Asset id {asset_id} not found.")
        return row[0]
    finally:
        conn.close()
