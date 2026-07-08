import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # All helper functions will read from this SQLite file

############################################################
# Utility helpers (internal – not meant to be called by LLM)
############################################################

def _fetch_one(query: str, params: Union[tuple, list] = ()) -> Union[float, None]:
    """Internal helper to execute a query that should return a single row / single value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None


def _fetch_all(query: str, params: Union[tuple, list] = ()) -> List[tuple]:
    """Internal helper to execute a query that returns multiple rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

###################################
# LLM-Facing Tool Functions
###################################

def get_impairment_amount(asset_name: str, fiscal_year: int) -> float:
    """
    Return the impairment amount (in millions USD) recognised for a specific asset
    in a given fiscal year.

    Parameters
    ----------
    asset_name : str
        The official name of the asset (e.g., "Deepwater").
    fiscal_year : int
        Four-digit fiscal year (e.g., 2010).

    Returns
    -------
    float
        Impairment amount for the asset in that year. If no record is found, returns 0.0.
    """
    amount = _fetch_one(
        """
        SELECT impairment_amount
        FROM impairments
        WHERE asset_name = ? AND fiscal_year = ?
        """,
        (asset_name, fiscal_year),
    )
    return float(amount) if amount is not None else 0.0


def list_assets_with_impairments(fiscal_year: int) -> List[str]:
    """
    List all asset names that recorded an impairment in the specified fiscal year.

    Parameters
    ----------
    fiscal_year : int
        Four-digit fiscal year.

    Returns
    -------
    List[str]
        Names of assets with impairments.
    """
    rows = _fetch_all(
        "SELECT asset_name FROM impairments WHERE fiscal_year = ?",
        (fiscal_year,),
    )
    return [r[0] for r in rows]


def get_total_impairments(fiscal_year: int) -> float:
    """
    Return the total impairment amount (in millions USD) recognised across all assets
    for the specified fiscal year.

    Parameters
    ----------
    fiscal_year : int
        Four-digit fiscal year.

    Returns
    -------
    float
        Total impairments for that year. Returns 0.0 if none found.
    """
    total = _fetch_one(
        "SELECT SUM(impairment_amount) FROM impairments WHERE fiscal_year = ?",
        (fiscal_year,),
    )
    return float(total) if total is not None else 0.0
