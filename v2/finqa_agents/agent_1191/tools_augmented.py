import sqlite3
from typing import List, Union

"""
Augmented Toolset for Synthetic Finance Environment
--------------------------------------------------
These helper functions wrap SQL queries against the (augmented) SQLite database
produced by `synthetic_db_generator_augmented.py`.  They purposefully expose
information in several granularities so that answering the question typically
requires calling more than one tool.

All amounts are expressed in **millions of USD** (consistent with the source
scenario).
"""

DB_PATH = "synthetic_finance.db"  # expected default DB name

#############################################
# Internal helpers (not exposed to the agent)
#############################################

def _fetch_one(query: str, params: Union[tuple, list] = ()) -> Union[float, int, str, None]:
    """Run a query that should return a single scalar value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None


def _fetch_all(query: str, params: Union[tuple, list] = ()) -> List[tuple]:
    """Run a query that returns multiple rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

###############################
# LLM-Facing Tool Definitions #
###############################

def find_asset_id(asset_name: str) -> int:
    """
    Return the internal numeric ID for a given asset name.

    Parameters
    ----------
    asset_name : str
        Official asset name (e.g., "Deepwater").

    Returns
    -------
    int
        Unique asset ID.  Returns -1 if the asset is not found.
    """
    asset_id = _fetch_one("SELECT id FROM assets WHERE name = ?", (asset_name,))
    return int(asset_id) if asset_id is not None else -1


def list_assets_with_impairments(fiscal_year: int) -> List[str]:
    """
    List all assets that recorded any impairment in the given fiscal year.

    Parameters
    ----------
    fiscal_year : int
        4-digit year (e.g., 2010)

    Returns
    -------
    List[str]
        Asset names.
    """
    rows = _fetch_all(
        """
        SELECT DISTINCT a.name
        FROM impairments       AS i
        JOIN assets            AS a ON a.id = i.asset_id
        WHERE i.fiscal_year = ?
        ORDER BY a.name
        """,
        (fiscal_year,),
    )
    return [r[0] for r in rows]


def get_impairment_amount(asset_name: str, fiscal_year: int, impairment_type: str = None) -> float:
    """
    Return the impairment amount for a particular asset in a specific year.

    If `impairment_type` is provided, only impairments of that type are
    considered; otherwise, the amounts for all impairment types are summed.

    Parameters
    ----------
    asset_name : str
        Asset to query (case-sensitive to DB entry).
    fiscal_year : int
        4-digit year.
    impairment_type : str, optional
        Filter by impairment_type (e.g., "Goodwill").  If omitted, sums across
        all types.

    Returns
    -------
    float
        Total impairment amount (millions USD).  Returns 0.0 when none found.
    """
    sql = (
        "SELECT SUM(amount_musd) "
        "FROM impairments i JOIN assets a ON a.id = i.asset_id "
        "WHERE a.name = ? AND i.fiscal_year = ?"
    )
    params = [asset_name, fiscal_year]
    if impairment_type is not None:
        sql += " AND i.impairment_type = ?"
        params.append(impairment_type)
    amount = _fetch_one(sql, tuple(params))
    return float(amount) if amount is not None else 0.0


def get_total_impairments(fiscal_year: int, impairment_type: str = None) -> float:
    """
    Calculate total impairments across *all* assets for the specified year.

    Parameters
    ----------
    fiscal_year : int
        4-digit year.
    impairment_type : str, optional
        Restrict the sum to a particular impairment_type.  If omitted, all types
        are included.

    Returns
    -------
    float
        Total impairment amount for that year (millions USD).
    """
    sql = "SELECT SUM(amount_musd) FROM impairments WHERE fiscal_year = ?"
    params = [fiscal_year]
    if impairment_type is not None:
        sql += " AND impairment_type = ?"
        params.append(impairment_type)
    total = _fetch_one(sql, tuple(params))
    return float(total) if total is not None else 0.0


def get_assets_in_segment(segment_name: str) -> List[str]:
    """
    Retrieve the list of assets that belong to a particular business segment.

    Although not directly required for the target question, it can serve as a
    useful helper or a potential distractor for an agent.
    """
    rows = _fetch_all(
        """
        SELECT a.name
        FROM assets a JOIN segments s ON s.id = a.segment_id
        WHERE s.name = ?
        ORDER BY a.name
        """,
        (segment_name,),
    )
    return [r[0] for r in rows]


def get_impairment_years_for_asset(asset_name: str) -> List[int]:
    """
    Return all fiscal years in which the specified asset recorded any impairment.
    Returned years are sorted ascending.
    """
    rows = _fetch_all(
        """
        SELECT DISTINCT fiscal_year
        FROM impairments i JOIN assets a ON a.id = i.asset_id
        WHERE a.name = ?
        ORDER BY fiscal_year
        """,
        (asset_name,),
    )
    return [r[0] for r in rows]