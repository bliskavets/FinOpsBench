import sqlite3
from datetime import datetime
from typing import List, Tuple, Optional

"""
Augmented tool-set that sits on top of the *augmented* version of the
synthetic_finance.db database.  None of the functions below expose raw SQL or
permit arbitrary querying – each is a narrowly-scoped abstraction intended to
simulate business-friendly data-access helpers that an LLM agent can compose to
solve finance-reasoning tasks.

Only a subset of these helpers is actually needed to compute the yearly
amortisation rate for Purchased Technology, but several additional – largely
irrelevant – helpers are provided to increase the search-space and encourage
multi-hop reasoning.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Core helpers that are SUFFICIENT (in composition) to answer the question
# ---------------------------------------------------------------------------

def get_asset_id_by_name(asset_name: str) -> int:
    """Return the unique *asset_id* for a given intangible-asset name.

    Raises
    ------
    KeyError
        If the provided *asset_name* does not exist (case-insensitive lookup).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT asset_id
          FROM intangible_assets
         WHERE lower(asset_name) = lower(?)
        """,
        (asset_name,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise KeyError(f"Asset '{asset_name}' not found in intangible_assets table.")
    return int(row[0])


def get_latest_useful_life_years(asset_id: int) -> int:
    """Retrieve the *most recent* useful-life figure (in years) for a given asset.

    The function looks at the *asset_useful_life* table and picks the record
    with the greatest *fiscal_year* for the specified *asset_id*.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT useful_life_years
          FROM asset_useful_life
         WHERE asset_id = ?
         ORDER BY fiscal_year DESC
         LIMIT 1
        """,
        (asset_id,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise KeyError(f"No useful-life data found for asset_id={asset_id}.")
    return int(row[0])


def get_amortization_method_name(asset_id: int) -> str:
    """Return the amortisation *method name* assigned to a specific asset.

    Example outputs: "Straight-line", "Units of production", etc.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT m.method_name
          FROM asset_amortization_policy p
          JOIN amortization_methods m ON m.method_id = p.method_id
         WHERE p.asset_id = ?
        """,
        (asset_id,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise KeyError(f"No amortisation policy found for asset_id={asset_id}.")
    return row[0]


def calculate_straight_line_amortization_rate(useful_life_years: int) -> float:
    """Convert a useful-life figure (years) into a straight-line amortisation rate.

    The rate equals 100 ÷ useful_life_years and is rounded to one decimal place.
    """
    if useful_life_years <= 0:
        raise ValueError("Useful life must be > 0 years.")
    return round(100.0 / useful_life_years, 1)

# ---------------------------------------------------------------------------
# Supplemental / distractor helpers – *not* required for the correct plan
# ---------------------------------------------------------------------------

def list_all_intangible_assets() -> List[Tuple[int, str]]:
    """Return a list of (asset_id, asset_name) pairs for *all* intangible assets."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT asset_id, asset_name FROM intangible_assets ORDER BY asset_name")
    rows = cur.fetchall()
    conn.close()
    return [(int(r[0]), r[1]) for r in rows]


def get_useful_life_history(asset_id: int) -> List[Tuple[int, int]]:
    """Return the complete (fiscal_year, useful_life_years) history for an asset."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT fiscal_year, useful_life_years
          FROM asset_useful_life
         WHERE asset_id = ?
         ORDER BY fiscal_year
        """,
        (asset_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [(int(r[0]), int(r[1])) for r in rows]


def get_average_impairment_charge(asset_id: int, lookback_years: int = 5) -> Optional[float]:
    """Return the average impairment charge over the *lookback_years* period.

    This helper is intentionally irrelevant for the amortisation-rate task,
    serving as a potential distraction.
    """
    current_year = datetime.utcnow().year
    earliest_year = current_year - lookback_years + 1

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT AVG(charge_amount)
          FROM impairment_charges
         WHERE asset_id = ?
           AND fiscal_year BETWEEN ? AND ?
        """,
        (asset_id, earliest_year, current_year),
    )
    row = cur.fetchone()
    conn.close()

    return None if row[0] is None else float(row[0])
