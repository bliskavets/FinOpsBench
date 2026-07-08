import sqlite3
from typing import List, Dict, Optional

"""
AUGMENTED TOOLKIT (finance-QA)
=============================
These helper functions provide a *layer of abstraction* over the augmented
SQLite database produced by `synthetic_db_generator_augmented.py`.

All figures that relate to consideration or asset values are expressed in
THOUSANDS of U.S. dollars, mirroring the source filing.  The caller can convert
into absolute dollars later by multiplying by 1,000 if desired.
"""

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance_augmented.db"  # path expected by evaluation harness

# ---------------------------------------------------------------------------
# Internal helpers (not intended to be called by the LLM)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple = ()):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # return rows as mapping for readability
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_acquisitions_by_acquirer(acquirer_name: str) -> List[Dict[str, str]]:
    """Return all acquisitions completed by a specific acquirer.

    Each element is a dict with keys: acquisition_id, target_name, close_date.
    """
    rows = _fetch_all(
        """
        SELECT acquisition_id, target_name, close_date
          FROM acquisitions
         WHERE LOWER(acquirer_name) = LOWER(?)
        ORDER BY close_date ASC;
        """,
        (acquirer_name,),
    )
    return [dict(r) for r in rows]


def get_asset_id_in_acquisition(acquisition_id: int, asset_name_keyword: str) -> Optional[int]:
    """Find the *first* asset whose name contains `asset_name_keyword` (ci-search)."""
    row = _fetch_one(
        """
        SELECT ia.asset_id
          FROM intangible_assets AS ia
          JOIN acquisition_assets AS link ON link.asset_id = ia.asset_id
         WHERE link.acquisition_id = ?
           AND LOWER(ia.asset_name) LIKE '%'||LOWER(?)||'%'
        LIMIT 1;
        """,
        (acquisition_id, asset_name_keyword),
    )
    return row[0] if row else None


def get_asset_value_thousands(asset_id: int) -> int:
    """Return the acquisition-date fair value (in thousands of $)."""
    row = _fetch_one(
        "SELECT acquisition_value_thousands FROM intangible_assets WHERE asset_id = ?;",
        (asset_id,),
    )
    if row is None:
        raise ValueError(f"Asset ID {asset_id} not found.")
    return row[0]


def get_asset_useful_life_years(asset_id: int) -> int:
    """Return the useful life in years stipulated in the amortisation policy."""
    row = _fetch_one(
        "SELECT useful_life_years FROM amortisation_policies WHERE asset_id = ?;",
        (asset_id,),
    )
    if row is None or row[0] is None:
        raise ValueError(f"Useful life not recorded for asset ID {asset_id}.")
    return row[0]


def compute_straight_line_amortisation(amount_thousands: int, useful_life_years: int) -> int:
    """Calculate yearly amortisation expense (in thousands of $) via straight-line."""
    if useful_life_years == 0:
        raise ZeroDivisionError("Useful life cannot be zero years.")
    return amount_thousands // useful_life_years

# ---------------------------------------------------------------------------
# Additional (distractor) utilities
# ---------------------------------------------------------------------------

def get_total_intangible_asset_value_for_acquisition(acquisition_id: int) -> int:
    """Return the *sum* of intangible asset values for a given acquisition (in $000)."""
    row = _fetch_one(
        """
        SELECT SUM(ia.acquisition_value_thousands)
          FROM intangible_assets AS ia
          JOIN acquisition_assets AS link ON link.asset_id = ia.asset_id
         WHERE link.acquisition_id = ?;
        """,
        (acquisition_id,),
    )
    return row[0] if row and row[0] is not None else 0


def list_assets_in_category(category_name: str) -> List[str]:
    """Return *all* asset names that fall within a particular category (decoy)."""
    rows = _fetch_all(
        """
        SELECT ia.asset_name
          FROM intangible_assets AS ia
          JOIN asset_categories AS cat ON cat.category_id = ia.category_id
         WHERE LOWER(cat.category_name) = LOWER(?);
        """,
        (category_name,),
    )
    return [r[0] for r in rows]  # simple list of strings
