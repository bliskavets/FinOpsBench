import sqlite3
from typing import List, Dict

"""
A richer set of tools that work with the *augmented* synthetic database.
The database schema is documented in ``synthetic_db_generator_augmented.py``.
All public functions below are available to an autonomous agent.  They are
written so that the answer to the target question requires **multiple
independent tool calls** (≥ 2 hops).
"""

_DB_PATH = "synthetic_finance.db"  # All tools expect the DB at this location

# ----------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ----------------------------------------------------------------------------

def _open_conn():
    conn = sqlite3.connect(_DB_PATH)
    # Convenience: return rows as dict-like objects
    conn.row_factory = sqlite3.Row
    return conn


# Cache the mapping <category_key> -> category_id for fast lookup.
# Filled on first use.
_category_cache: Dict[str, int] = {}


def _ensure_category_cache():
    if _category_cache:
        return
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, category_key FROM line_item_categories;")
        for row in cur.fetchall():
            _category_cache[row["category_key"]] = row["id"]


# ----------------------------------------------------------------------------
# Public Tools
# ----------------------------------------------------------------------------

def list_core_reorganization_categories() -> List[str]:
    """Return the canonical list of line-item *category keys* that comprise
    total re-organisation costs in management reporting.

    An analyst can iterate over this list and fetch the year-specific
    amounts via :pyfunc:`get_reorganization_amount`.
    """
    # NOTE: These are the five categories that make up the 2013 total in the
    # original filing.  We hard-code them so an agent has to request the
    # amounts individually and later sum them.
    return [
        "labour_related_deemed_claim",
        "aircraft_facility_financing",
        "fair_value_conversion_discount",
        "professional_fees",
        "other",
    ]


def list_all_available_categories() -> List[str]:
    """Return *every* category key present in the database (distractor tool).

    This includes irrelevant items such as tax adjustments or hedging gains
    that are **not** part of total re-organisation costs.
    """
    _ensure_category_cache()
    return sorted(_category_cache.keys())


def get_reorganization_amount(year: int, category_key: str) -> float:
    """Retrieve the amount (in millions USD) reported for *category_key* in
    *year*.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2013)
    category_key : str
        One of the keys returned by :pyfunc:`list_core_reorganization_categories`.

    Returns
    -------
    float
        Reported amount in millions USD.
    """
    _ensure_category_cache()
    if category_key not in _category_cache:
        raise ValueError(f"Unknown category_key: {category_key}")

    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT r.amount_millions
            FROM reorg_line_items r
            JOIN fiscal_years fy   ON fy.id = r.fy_id
            WHERE fy.year = ? AND r.category_id = ?
            LIMIT 1;
            """,
            (year, _category_cache[category_key]),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No reorganisation amount recorded for {category_key} in {year}."
            )
        return float(row["amount_millions"])


def sum_amounts(amounts: List[float]) -> float:
    """Utility helper that returns the arithmetic sum of a list of numbers."""
    return float(sum(amounts))


def compute_percentage(numerator: float, denominator: float, precision: int = 1) -> str:
    """Compute *numerator / denominator × 100* and format the result.

    The value is rounded to ``precision`` decimal places and suffixed with
    the percent sign.
    """
    if denominator == 0:
        raise ZeroDivisionError("Cannot compute a percentage with a zero denominator.")
    pct = numerator / denominator * 100
    return f"{pct:.{precision}f}%"


# What we expose to agent frameworks
__all__ = [
    "list_core_reorganization_categories",
    "list_all_available_categories",
    "get_reorganization_amount",
    "sum_amounts",
    "compute_percentage",
]