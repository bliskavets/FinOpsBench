"""tools_augmented.py
=================================
A richer set of tools that sit on top of the *augmented* synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

The tools are intentionally granular so that answering the target question
requires multiple, composable calls rather than a single direct lookup.
"""

import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location – test harness will ensure the file exists

# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Tuple:
    """Execute *query* (read-only) and return the first row (may be `None`)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools – Acquisition navigation
# ---------------------------------------------------------------------------

def get_acquisition_id(acquirer_name: str, target_name: str) -> int:
    """
    Return the *acquisition_id* for the given `acquirer_name` ▸ `target_name`
    pair.  Raises `ValueError` if no record exists.
    """
    row = _fetch_one(
        """
        SELECT a.acquisition_id
        FROM acquisitions AS a
        JOIN companies AS c1 ON a.acquirer_id = c1.company_id
        JOIN companies AS c2 ON a.target_id   = c2.company_id
        WHERE c1.name = ? AND c2.name = ?
        """,
        (acquirer_name, target_name),
    )
    if row is None:
        raise ValueError("Acquisition not found for the provided companies.")
    return int(row[0])


def get_total_purchase_price(acquisition_id: int) -> float:
    """Return the *total purchase price consideration* (USD) for the
    specified acquisition."""
    row = _fetch_one(
        "SELECT total_purchase_price_usd FROM acquisitions WHERE acquisition_id = ?;",
        (acquisition_id,),
    )
    if row is None or row[0] is None:
        raise ValueError("Total purchase price not found for acquisition_id = %s" % acquisition_id)
    return float(row[0])


def list_allocation_categories(acquisition_id: int) -> List[str]:
    """Return the list of allocation *category* names for a given acquisition."""
    rows = _fetch_all(
        "SELECT DISTINCT category FROM allocation_items WHERE acquisition_id = ?;",
        (acquisition_id,),
    )
    return [r[0] for r in rows]


def get_allocation_amount(acquisition_id: int, category: str) -> float:
    """Return the amount (USD) allocated to *category* for this acquisition."""
    row = _fetch_one(
        """
        SELECT amount_usd
        FROM allocation_items
        WHERE acquisition_id = ? AND category = ?
        """,
        (acquisition_id, category),
    )
    if row is None or row[0] is None:
        raise ValueError("Allocation amount not found for the specified category.")
    return float(row[0])


# ---------------------------------------------------------------------------
# Classification helpers – what counts as an *identifiable intangible*?
# ---------------------------------------------------------------------------

# Simple hard-coded mapping for the synthetic environment.
_INTANGIBLE_CATEGORIES = {
    "Developed Technology",
    "Customer Relationships",
    "Trade Names",
    "Backlog",
}

_TANGIBLE_CATEGORIES = {
    "PP&E",
}

_OTHER_CATEGORIES = {
    "Goodwill",  # excluded intentionally – not an *identifiable* intangible
    "Deferred Tax Asset",
}


def classify_category(category: str) -> str:
    """Return a high-level classification for *category*.
    Possible outputs: "intangible", "tangible", "other"."""
    if category in _INTANGIBLE_CATEGORIES:
        return "intangible"
    if category in _TANGIBLE_CATEGORIES:
        return "tangible"
    return "other"


def sum_allocation_for_type(acquisition_id: int, asset_type: str) -> float:
    """Sum *amount_usd* for all allocation rows whose classification equals
    `asset_type` (e.g., "intangible")."""
    if asset_type not in {"intangible", "tangible", "other"}:
        raise ValueError("Invalid asset_type. Must be 'intangible', 'tangible', or 'other'.")

    rows = _fetch_all(
        "SELECT category, amount_usd FROM allocation_items WHERE acquisition_id = ?;",
        (acquisition_id,),
    )
    total = 0.0
    for cat, amt in rows:
        if classify_category(cat) == asset_type:
            total += float(amt)
    return total

# ---------------------------------------------------------------------------
# Generic maths helpers
# ---------------------------------------------------------------------------

def calculate_ratio(numerator: float, denominator: float) -> float:
    """Return *numerator / denominator* × 100 (percentage). Raises if denom is 0."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    return (numerator / denominator) * 100.0

# ---------------------------------------------------------------------------
# Misc. distraction / utility tools (do *not* help with the answer)
# ---------------------------------------------------------------------------

def get_random_financial_tip() -> str:
    """Return a random but plausible financial tip (irrelevant to the task)."""
    import random
    tips = [
        "Diversify your portfolio to mitigate risk.",
        "Monitor cash flows regularly to maintain liquidity.",
        "Consider currency hedging when operating internationally.",
        "Reinvest earnings for compounded growth.",
    ]
    return random.choice(tips)
