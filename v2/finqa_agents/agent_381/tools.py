"""Tools for querying intangible asset data and performing amortization calculations.
All tools hide the underlying database details and expose small, task-oriented helper
functions to an agent.  The database file must already exist (it is produced by
`synthetic_db_generator.py`).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helper (NOT exposed as a tool) ------------------------------------
# ---------------------------------------------------------------------------

def _open_conn() -> sqlite3.Connection:
    """Open a read-only connection to the synthetic database."""
    # Use URI to force read-only; if that fails fall back to normal connect.
    db_uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    try:
        return sqlite3.connect(db_uri, uri=True)
    except sqlite3.OperationalError:
        # DB might not have URI read-only support; just open normally.
        return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Exposed tools --------------------------------------------------------------
# ---------------------------------------------------------------------------

def list_intangible_asset_categories() -> List[str]:
    """
    Return a list of all intangible asset categories stored in the finance database.
    This is a discovery helper for an agent that does not yet know the available
    categories.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT asset_category FROM intangible_assets ORDER BY asset_category ASC;")
        rows = [r[0] for r in cur.fetchall()]
    return rows


def get_useful_life_years(asset_category: str) -> float:
    """
    Given the exact name of an intangible asset category, return its weighted
    average useful life in years.
    Raises ValueError if the category does not exist.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT useful_life_years
            FROM intangible_assets
            WHERE lower(asset_category) = lower(?)
            LIMIT 1;
            """,
            (asset_category,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown intangible asset category: {asset_category}")
    return float(row[0])


def calculate_yearly_amortization_rate(useful_life_years: float, *, decimals: int = 1) -> str:
    """
    Convert a useful life (in years) to an average yearly amortization rate
    expressed as a percentage string (e.g., "14.3%").  The percentage is
    rounded to the number of decimal places specified by `decimals`.
    
    Formula: rate = 1 / useful_life_years * 100
    """
    if useful_life_years <= 0:
        raise ValueError("Useful life must be positive.")
    rate = 100.0 / useful_life_years
    rounded = round(rate, decimals)
    return f"{rounded}%"