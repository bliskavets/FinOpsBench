import sqlite3
from pathlib import Path
from math import floor
from typing import List, Tuple, Optional

# Absolute path to the synthetic database that was created by ``synthetic_db_generator.py``.
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################
# Helper to run one-off queries
###############################

def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Utility to fetch a single row from the sqlite DB (internal use only)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Utility to fetch all rows from the sqlite DB (internal use only)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################
# Public tools for the agent  #
###############################

def list_intangible_categories() -> List[str]:
    """
    Return a list of all intangible asset categories that the Company recognised in the
    purchase price allocation.  Each category corresponds to a separately identified
    intangible asset class that is being amortised.
    """
    rows = _fetch_all("SELECT category FROM intangible_details ORDER BY category ASC")
    return [r[0] for r in rows]


def get_intangible_amount(category: str) -> float:
    """
    Given one intangible asset *category* (e.g. "customer-related" or "network location"),
    return the carrying amount of that category stated in **millions of US dollars**.
    If the category does not exist, a ValueError is raised.
    """
    row = _fetch_one(
        "SELECT amount_millions FROM intangible_details WHERE category = ?", (category,)
    )
    if row is None:
        raise ValueError(f"Unknown intangible category '{category}'.")
    return float(row[0])


def get_useful_life(asset_type: str) -> int:
    """
    Return the straight-line useful life (in years) that the Company assigns to the
    specified *asset_type*.  The *asset_type* should match one of the categories obtained
    from `list_intangible_categories()`.
    """
    row = _fetch_one(
        "SELECT useful_life_years FROM amortization_policies WHERE asset_type = ?",
        (asset_type,),
    )
    if row is None:
        raise ValueError(f"No amortisation policy found for asset type '{asset_type}'.")
    return int(row[0])


def compute_annual_amortization(amount_millions: float, useful_life_years: int) -> float:
    """
    Compute the annual straight-line amortisation expense (in millions) for an intangible
    asset that costs *amount_millions* and is amortised over *useful_life_years* years.
    The result is **truncated** (floored) to one decimal place in line with typical
    financial statement rounding conventions.
    """
    if useful_life_years <= 0:
        raise ValueError("Useful life must be a positive integer.")
    raw_annual = amount_millions / useful_life_years
    annual_truncated = floor(raw_annual * 10) / 10.0
    return annual_truncated
