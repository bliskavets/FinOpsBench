"""tools_augmented.py – Step 6 (augmented toolset)

This module exposes a *richer* collection of helper functions that wrap the
augmented SQLite database generated in step 5.  The correct path to derive the
answer intentionally takes **multiple hops**:

1.  Use `resolve_category_id()` to translate a human-readable name – e.g.
    "equity" – into the internal numeric identifier stored in the
    `asset_categories` table.
2.  Feed that identifier into `fetch_sensitivity_measure()` together with the
    desired *year* (2013) and *measure* ("10pct") to obtain the amount (in
    millions).
3.  Repeat the above for the "total" category.
4.  Call `compute_percentage()` with the two numbers to arrive at the answer
    (rounded to the nearest whole percent and returned as a string like
    "60%".)

Several additional, distracting utilities are provided (e.g.
`list_asset_categories`, `list_available_measures`, `get_macro_factors`) which
are *not* required but make the environment more realistic.
"""
from __future__ import annotations

import os
import sqlite3
from functools import lru_cache
from typing import Dict, List, Tuple, Union

# ---------------------------------------------------------------------------
# Database connection helper
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a new SQLite connection opened in read-only mode when possible."""
    uri = f"file:{_DB_PATH}?mode=ro"
    try:
        return sqlite3.connect(uri, uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Core tools that an agent *should* combine to reach the correct answer
# ---------------------------------------------------------------------------

def resolve_category_id(name: str) -> int:
    """Translate a human-readable *name* (case-insensitive) into its primary-key
    `id` as stored in `asset_categories`.

    Raises
    ------
    ValueError
        If the supplied name cannot be resolved.
    """
    name_norm = name.strip().lower()
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT id FROM asset_categories WHERE lower(name) = ? LIMIT 1;",
            (name_norm,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown asset category: '{name}'.")
    (cat_id,) = row
    return int(cat_id)


def fetch_sensitivity_measure(
    category_id: int,
    year: int,
    measure: str = "10pct",
) -> float:
    """Return the *amount* (in millions) for the given combination.

    Parameters
    ----------
    category_id
        The primary-key obtained from `resolve_category_id()`.
    year
        Calendar year (e.g. 2013).
    measure
        Risk measure label – defaults to "10pct".
    """

    measure_norm = measure.strip().lower()
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount FROM sensitivity_measures
            WHERE category_id = ? AND year = ? AND lower(measure) = ?
            LIMIT 1;
            """,
            (category_id, year, measure_norm),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No sensitivity data for category_id={category_id}, year={year}, measure='{measure}'."
        )
    (amount,) = row
    return float(amount)


def compute_percentage(part: Union[int, float], whole: Union[int, float]) -> str:
    """Compute *part / whole* as an integer-rounded percentage string ("60%")"""
    whole_val = float(whole)
    if whole_val == 0:
        raise ZeroDivisionError("'whole' cannot be zero when computing percentage.")
    pct = round((float(part) / whole_val) * 100)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# Supplementary / exploratory helpers (decoys & quality-of-life functions)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=32)
def list_asset_categories() -> List[str]:
    """Return all asset-category names (lower-cased) present in the DB."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT lower(name) FROM asset_categories ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def list_available_measures(category_id: int) -> List[str]:
    """List distinct risk-measure labels for a given *category_id*."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT DISTINCT lower(measure) FROM sensitivity_measures WHERE category_id = ?;",
            (category_id,),
        )
        return [row[0] for row in cur.fetchall()]


def describe_category(category_id: int) -> str:
    """Return the textual description (if any) for the given asset category."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT coalesce(description, '') FROM asset_categories WHERE id = ?;",
            (category_id,),
        )
        row = cur.fetchone()
    return row[0] if row else ""


def get_macro_factors(year: int) -> Dict[str, float]:
    """Retrieve macro-economic factors for *year* (decoy, not needed to solve)."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT gdp_growth, inflation, unemployment FROM macro_factors WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No macro-factor data for year {year}.")
    gdp, infl, unemp = row
    return {"gdp_growth": gdp, "inflation": infl, "unemployment": unemp}


# ---------------------------------------------------------------------------
# Public exports
# ---------------------------------------------------------------------------
__all__ = [
    "resolve_category_id",
    "fetch_sensitivity_measure",
    "compute_percentage",
    "list_asset_categories",
    "list_available_measures",
    "describe_category",
    "get_macro_factors",
]
