import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
# Default location of the augmented SQLite database that
# `synthetic_db_generator_augmented.py` creates.
DEFAULT_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal DB-access helpers (not exposed as agent tools)
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute *query* against the augmented database and return *all* rows.

    If the database file is missing the function raises *FileNotFoundError* in
    order to surface environment-setup problems early.
    """
    if not DEFAULT_DB_PATH.exists():
        raise FileNotFoundError(
            "Augmented synthetic finance DB not found. Make sure "
            "synthetic_db_generator_augmented.py has been executed first."
        )

    with sqlite3.connect(DEFAULT_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows


def _fetch_single_value(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run *query* expecting **at most** one row and return its first column.

    Returns *None* if the query yields no rows.
    """
    rows = _run_query(query, params)
    if not rows:
        return None
    return rows[0][0]


# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are the functions the agent can call
# ---------------------------------------------------------------------------

# NOTE: Some of the tools below are *useful* for solving the benchmark task,
# while others are merely *plausible* but irrelevant.  The agent needs to
# decide which ones to use.


def get_asset_id(asset_name: str) -> int:
    """Return the *asset_id* corresponding to *asset_name* (case-insensitive).

    Raises
    ------
    ValueError
        If the provided *asset_name* does not exist in the *assets* table.
    """
    asset_id = _fetch_single_value(
        """
        SELECT asset_id
        FROM   assets
        WHERE  lower(asset_name) = lower(?)
        LIMIT  1;
        """,
        (asset_name,),
    )
    if asset_id is None:
        raise ValueError(f"Asset named '{asset_name}' not found in database.")
    return int(asset_id)


def get_useful_life_years(asset_id: int) -> float:
    """Given an *asset_id* return its *useful_life_years*.

    For assets with no finite life the function returns **0.0**.
    """
    life = _fetch_single_value(
        """
        SELECT useful_life_years
        FROM   asset_useful_life
        WHERE  asset_id = ?
        LIMIT  1;
        """,
        (asset_id,),
    )
    if life is None:
        raise ValueError(f"Useful life not recorded for asset_id {asset_id}.")
    return float(life)


def list_asset_ids_by_category(category_name: str) -> List[int]:
    """Return all *asset_id* values that belong to *category_name*.

    The function can be handy when an agent wants to explore the dataset based
    on categories (e.g. "Intangible", "Tangible", etc.).  It is **not**
    required to solve the benchmark question but may serve as a distractor.
    """
    rows = _run_query(
        """
        SELECT a.asset_id
        FROM   assets AS a
               JOIN asset_categories AS c USING (category_id)
        WHERE  lower(c.category_name) = lower(?);
        """,
        (category_name,),
    )
    return [int(r[0]) for r in rows]


def get_asset_name(asset_id: int) -> str:
    """Return *asset_name* for a given *asset_id*.
    Mostly useful when an agent iterates through many IDs (possible decoy).
    """
    name = _fetch_single_value(
        "SELECT asset_name FROM assets WHERE asset_id = ?;",
        (asset_id,),
    )
    if name is None:
        raise ValueError(f"asset_id {asset_id} does not exist.")
    return str(name)


# ---------------------------------------------------------------------------
# Generic accounting helpers (domain logic – still public tools)
# ---------------------------------------------------------------------------

def compute_yearly_amortization_rate(useful_life_years: float) -> float:
    """Compute the straight-line amortisation rate as a decimal fraction.

    Assets with *useful_life_years* <= 0 (indefinite) raise *ValueError* since
    amortisation is not applicable.
    """
    if useful_life_years <= 0:
        raise ValueError("Cannot compute amortisation rate for indefinite-life assets.")
    return 1.0 / useful_life_years


def format_rate_as_percentage(rate: float, decimals: int = 1) -> str:
    """Format *rate* (e.g. 0.125) into a human-readable percentage string.

    Trailing zeros and unnecessary decimal points are stripped so that
    0.125 -> "12.5%" and 0.2 -> "20%".
    """
    percentage = rate * 100.0
    formatted = f"{percentage:.{decimals}f}".rstrip("0").rstrip(".")
    return f"{formatted}%"


# ---------------------------------------------------------------------------
# DECOY / DISTRACTOR TOOLS (not needed to get the correct answer)
# ---------------------------------------------------------------------------

def list_assets_with_useful_life_between(min_years: float, max_years: float) -> List[str]:
    """Return asset names whose useful life is between *min_years* and *max_years*.
    This tool produces a lot of irrelevant data that may draw the agent's
    attention away from the optimal path.
    """
    rows = _run_query(
        """
        SELECT a.asset_name
        FROM   asset_useful_life AS ul
               JOIN assets AS a USING (asset_id)
        WHERE  ul.useful_life_years BETWEEN ? AND ?;
        """,
        (min_years, max_years),
    )
    return [r[0] for r in rows]


def get_random_financial_ratio(asset_name: str) -> float:
    """Return a dummy financial ratio for *asset_name* (pure noise)."""
    import random
    random.seed(hash(asset_name) % (2 ** 32))
    return round(random.uniform(0.1, 2.0), 3)
