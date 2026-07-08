import sqlite3
from functools import lru_cache
from typing import List

"""
tools_augmented.py
------------------
High-level, read-only helper functions ("tools") that an agent can invoke to
reason over the *augmented* synthetic_finance.db created by
`synthetic_db_generator_augmented.py`.

The schema (quick recap):
    asset_class(id, name, category)
    aus_amount(id, asset_class_id, year, amount_billion)

Design notes for tool set
=========================
1.  The target question requires the agent to discover what **percentage** of
    *long-term* AUS is comprised of **Fixed Income** in 2016.
2.  The DB no longer stores a pre-computed "total long-term" value; therefore
    the agent has to *aggregate* over all rows whose asset class belongs to
    category = 'long_term'.  The most direct route is a two-hop path:
        a)  sum_category_assets('long_term', 2016)  –> denominator
        b)  get_asset_amount('Fixed Income', 2016)  –> numerator
        c)  calculate_percentage(numerator, denominator)
3.  To make the environment less trivial we also expose a handful of
    *distractor* tools that could lead an agent astray (e.g. computing the
    percentage against **total** AUS instead of long-term AUS).
"""

DB_PATH = "synthetic_finance.db"  # expected location on disk

# ---------------------------------------------------------------------------
# Internal helper – *not* part of public tool surface (no docstring on purpose)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only SQLite connection to the finance database."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tools (each function below is intended to be used as an agent tool)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def list_all_categories() -> List[str]:
    """Return a list of distinct asset categories present in the DB."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT DISTINCT category FROM asset_class ORDER BY category;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


@lru_cache(maxsize=None)
def list_asset_classes_by_category(category: str) -> List[str]:
    """Return asset-class *names* that belong to the given category (case-insensitive)."""
    category = category.strip().lower()
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT name
            FROM asset_class
            WHERE lower(category) = ?
            ORDER BY name;
            """,
            (category,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


@lru_cache(maxsize=None)
def get_asset_amount(asset_class_name: str, year: int):
    """Return the AUS *amount_billion* for a single asset class & year or None if absent."""
    asset_class_name = asset_class_name.strip().lower()
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT aa.amount_billion
            FROM aus_amount aa
            JOIN asset_class ac ON ac.id = aa.asset_class_id
            WHERE lower(ac.name) = ? AND aa.year = ?
            LIMIT 1;
            """,
            (asset_class_name, year),
        )
        row = cur.fetchone()
    return row[0] if row else None


def sum_category_assets(category: str, year: int):
    """Sum *amount_billion* across all asset classes in the specified category & year."""
    category = category.strip().lower()
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT SUM(aa.amount_billion)
            FROM aus_amount aa
            JOIN asset_class ac ON ac.id = aa.asset_class_id
            WHERE lower(ac.category) = ? AND aa.year = ?;
            """,
            (category, year),
        )
        row = cur.fetchone()
    return row[0] if row else None


def calculate_percentage(part: float, whole: float, precision: int = 0) -> str:
    """Return string like "59%" or with decimals if *precision* > 0."""
    if whole == 0:
        raise ValueError("Cannot calculate percentage with a zero denominator")
    pct = (part / whole) * 100
    if precision > 0:
        return f"{pct:.{precision}f}%"
    return f"{round(pct)}%"

# ---------------------------------------------------------------------------
# Extra / potentially misleading helper tools (still useful in other queries)
# ---------------------------------------------------------------------------

def get_asset_category(asset_class_name: str) -> str:
    """Return the category (e.g. 'long_term') for the given asset class name."""
    asset_class_name = asset_class_name.strip().lower()
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT category FROM asset_class WHERE lower(name) = ?;",
            (asset_class_name,),
        )
        row = cur.fetchone()
    return row[0] if row else None


def total_assets_under_supervision(year: int):
    """Return the sum of *all* AUS amounts (long-term + liquidity + other) for a year."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT SUM(amount_billion) FROM aus_amount WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    return row[0] if row else None

# Re-export what should be publicly visible when doing `from tools_augmented import *`
__all__ = [
    "list_all_categories",
    "list_asset_classes_by_category",
    "get_asset_amount",
    "sum_category_assets",
    "calculate_percentage",
    # extras
    "get_asset_category",
    "total_assets_under_supervision",
]