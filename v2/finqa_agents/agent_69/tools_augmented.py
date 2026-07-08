"""tools_augmented.py

Augmented tool-set that interfaces with the *augmented* synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.  The design purposefully
exposes information at a *category* level only so that an agent must aggregate
figures across multiple categories to arrive at the final answer.  A handful of
extra, irrelevant tools are included to increase the search space.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
#                              DB CONNECTION                                 #
###############################################################################

_DEFAULT_DB_PATH = Path("synthetic_finance.db")


def _get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:  # noqa: D401
    """Return a read-only connection to the SQLite database."""

    target = Path(db_path) if db_path else _DEFAULT_DB_PATH
    if not target.exists():
        raise FileNotFoundError(
            f"Database file '{target}' not found. Run the DB generator first."
        )

    uri = f"file:{target}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)

###############################################################################
#                               CORE TOOLS                                   #
###############################################################################


def list_intangible_asset_categories() -> List[str]:
    """Return *all* intangible asset category names present in the DB."""
    query = "SELECT name FROM intangible_asset_categories ORDER BY name;"
    with _get_connection() as conn:
        rows = conn.execute(query).fetchall()
    return [r[0] for r in rows]


def get_amortisable_intangible_categories() -> List[str]:
    """Return a list of category names that are amortisable (i.e. subject to amortisation)."""
    query = (
        "SELECT name FROM intangible_asset_categories "
        "WHERE is_amortisable = 1 ORDER BY name;"
    )
    with _get_connection() as conn:
        rows = conn.execute(query).fetchall()
    return [r[0] for r in rows]


def is_category_amortisable(category: str) -> bool:
    """Boolean helper – is the provided category amortisable?"""
    query = (
        "SELECT is_amortisable FROM intangible_asset_categories "
        "WHERE name = ? LIMIT 1;"
    )
    with _get_connection() as conn:
        row = conn.execute(query, (category,)).fetchone()
    if row is None:
        raise ValueError(f"Unknown category '{category}'.")
    return bool(row[0])


def get_accumulated_amortisation_thousand(category: str, year: int) -> float:
    """Return accumulated amortisation for a *single* category & year, in THOUSANDS USD."""
    query = (
        "SELECT accumulated_thousand FROM intangible_asset_balances "
        "JOIN intangible_asset_categories ON intangible_asset_categories.id = intangible_asset_balances.category_id "
        "WHERE intangible_asset_categories.name = ? AND intangible_asset_balances.year = ? LIMIT 1;"
    )
    with _get_connection() as conn:
        row = conn.execute(query, (category, year)).fetchone()
    if row is None:
        raise ValueError(
            f"No accumulated amortisation recorded for category '{category}' in {year}."
        )
    return float(row[0])


def get_annual_amortisation_expense(category: str, year: int) -> float:
    """Return the amortisation expense (in *millions* USD) for a given category & year."""
    query = (
        "SELECT expense_million FROM amortisation_expense "
        "JOIN intangible_asset_categories ON intangible_asset_categories.id = amortisation_expense.category_id "
        "WHERE intangible_asset_categories.name = ? AND amortisation_expense.year = ? LIMIT 1;"
    )
    with _get_connection() as conn:
        row = conn.execute(query, (category, year)).fetchone()
    if row is None:
        raise ValueError(
            f"No amortisation expense found for category '{category}' in {year}."
        )
    return float(row[0])


def convert_thousand_to_million(amount_thousand: float) -> float:
    """Utility: convert a *thousand-denominated* amount to millions."""
    return amount_thousand / 1_000.0


def sum_numbers(numbers: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers."""
    total = 0.0
    for n in numbers:
        total += n
    return total

###############################################################################
#                             DISTRACTOR TOOLS                               #
###############################################################################


def goodwill_impairment_status() -> str:
    """Irrelevant for the main task – included to mislead careless agents."""
    # hard-coded because the scenario explicitly says goodwill was not impaired.
    return "Goodwill was not impaired."


def get_non_amortisable_categories() -> List[str]:
    """Return a list of categories that are *not* amortisable (noise)."""
    query = (
        "SELECT name FROM intangible_asset_categories WHERE is_amortisable = 0 ORDER BY name;"
    )
    with _get_connection() as conn:
        rows = conn.execute(query).fetchall()
    return [r[0] for r in rows]
