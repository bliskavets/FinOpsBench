import sqlite3
from pathlib import Path
from math import floor
from typing import List, Tuple, Optional

"""
A richer set of human-readable helper tools that sit **on top** of the augmented
synthetic finance database created by `synthetic_db_generator_augmented.py`.
Every public function exposed here can be invoked by an LLM agent through the
smol-agents interface.

All monetary amounts handled by the tools are stated in *millions of US dollars*
unless explicitly noted otherwise.
"""

###############################################################################
#  Location of the SQLite DB                                                  #
###############################################################################

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
#  Internal lightweight SQL helpers                                           #
###############################################################################

def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Execute *query* and return the first row (or ``None``)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute *query* and return *all* rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
#  Public tools (visible to the agent)                                        #
###############################################################################

# --------------------------------------------------------------------------- #
#   Acquisition navigation                                                    #
# --------------------------------------------------------------------------- #

def list_acquisitions() -> List[str]:
    """Return the *names* of every acquisition stored in the database."""
    rows = _fetch_all("SELECT name FROM acquisitions ORDER BY close_date ASC")
    return [r[0] for r in rows]


def describe_acquisition(acquisition_name: str) -> str:
    """Return a short textual description for the given *acquisition_name*."""
    row = _fetch_one(
        "SELECT description FROM acquisitions WHERE name = ?", (acquisition_name,)
    )
    if row is None:
        raise ValueError(f"No such acquisition: {acquisition_name}")
    return row[0]

# --------------------------------------------------------------------------- #
#   Purchase-price allocation (PPA) line items                                #
# --------------------------------------------------------------------------- #

def get_ppa_item_value(acquisition_name: str, item: str) -> float:
    """
    Return a specific PPA *item* amount (in **millions**) for the stated
    *acquisition_name*.
    Example items include ``"intangible assets"`` or ``"goodwill"``.
    The raw data are stored in *thousands*; the helper converts to millions for
    convenience.
    """
    row = _fetch_one(
        """
        SELECT p.value_thousands
        FROM ppa_items p
        JOIN acquisitions a ON a.id = p.acquisition_id
        WHERE a.name = ? AND p.item = ?
        """,
        (acquisition_name, item),
    )
    if row is None:
        raise ValueError(
            f"Item '{item}' not found for acquisition '{acquisition_name}'."
        )
    return row[0] / 1_000.0  # to millions

# --------------------------------------------------------------------------- #
#   Intangible asset break-down                                               #
# --------------------------------------------------------------------------- #

def list_intangible_categories(acquisition_name: str) -> List[str]:
    """List the intangible-asset categories recognised in *acquisition_name*."""
    rows = _fetch_all(
        """
        SELECT c.name
        FROM intangible_amounts ia
        JOIN acquisitions  a ON a.id = ia.acquisition_id
        JOIN intangible_categories c ON c.id = ia.category_id
        WHERE a.name = ?
        ORDER BY c.name ASC
        """,
        (acquisition_name,),
    )
    return [r[0] for r in rows]


def get_intangible_amount(acquisition_name: str, category: str) -> float:
    """
    Return the carrying amount (in millions) for the specified *category* within
    *acquisition_name*.
    """
    row = _fetch_one(
        """
        SELECT ia.amount_millions
        FROM intangible_amounts ia
        JOIN acquisitions a          ON a.id = ia.acquisition_id
        JOIN intangible_categories c ON c.id = ia.category_id
        WHERE a.name = ? AND c.name = ?
        """,
        (acquisition_name, category),
    )
    if row is None:
        raise ValueError(
            f"Category '{category}' not recorded for acquisition '{acquisition_name}'."
        )
    return float(row[0])

# --------------------------------------------------------------------------- #
#   Amortisation policies & arithmetic                                        #
# --------------------------------------------------------------------------- #

def get_useful_life(category: str) -> int:
    """Return the straight-line useful life (in years) for the *category*."""
    row = _fetch_one(
        """
        SELECT ap.useful_life_years
        FROM amortization_policies ap
        JOIN intangible_categories c ON c.id = ap.category_id
        WHERE c.name = ?
        """,
        (category,),
    )
    if row is None:
        raise ValueError(f"No amortisation policy found for category '{category}'.")
    return int(row[0])


def compute_annual_amortization(amount_millions: float, useful_life_years: int) -> float:
    """
    Compute the *annual* straight-line amortisation expense and truncate (floor)
    the result to one decimal place.
    """
    if useful_life_years <= 0:
        raise ValueError("Useful life must be positive.")
    raw = amount_millions / useful_life_years
    return floor(raw * 10) / 10.0

# --------------------------------------------------------------------------- #
#   Convenience / composite helper                                            #
# --------------------------------------------------------------------------- #

def total_intangible_amount(acquisition_name: str, categories: List[str]) -> float:
    """Return the *combined* amount (in millions) for a list of *categories*."""
    total = 0.0
    for cat in categories:
        total += get_intangible_amount(acquisition_name, cat)
    return round(total, 2)

