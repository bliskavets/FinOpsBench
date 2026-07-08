"""
A richer, more fine-grained collection of *tool* functions that operate on
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.

The goals for this module are twofold:
  1. Provide everything an agent *needs* to ultimately compute the answer to
     the target question (percentage of 2019 long-term-debt commitments).
  2. Also expose additional, plausible-looking utilities that are *not*
     required, thereby increasing the branching factor of the search space.

Design notes
------------
*   The underlying DB is highly normalised.  In order to discourage direct
    SQL tinkering, we wrap the joins in tight helper functions and surface
    only domain-specific operations.
*   Period and category lookup are intentionally separated from the numeric
    retrieval so the agent has to chain multiple tool calls or at least think
    about alias resolution.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Configuration helpers
# ---------------------------------------------------------------------------
_DB_PATH_ENV = "SYNTHETIC_FINANCE_DB_PATH"
_DEFAULT_DB_PATH = "synthetic_finance.db"


def _get_db_path() -> str:
    """Return the path to the SQLite DB, allowing ENV override."""
    return os.environ.get(_DB_PATH_ENV, _DEFAULT_DB_PATH)


# ---------------------------------------------------------------------------
# Low-level DB helpers (private)
# ---------------------------------------------------------------------------

def _run_query(q: str, params: Tuple = ()) -> List[Tuple]:
    db_path = _get_db_path()
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"SQLite DB not located at '{db_path}'.  Did you generate it?"
        )
    con = sqlite3.connect(db_path)
    try:
        cur = con.cursor()
        cur.execute(q, params)
        return cur.fetchall()
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

# -- Category helpers --------------------------------------------------------

def list_all_category_names() -> List[str]:
    """Return all canonical category names in alphabetical order."""
    rows = _run_query("SELECT name FROM categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def list_aliases_for_category(category_name: str) -> List[str]:
    """Return every textual alias that maps to the given canonical category."""
    rows = _run_query(
        """
        SELECT ca.alias
        FROM category_aliases ca
        JOIN categories c ON c.id = ca.category_id
        WHERE LOWER(c.name) = LOWER(?)
        ORDER BY ca.alias;
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def resolve_category_alias(alias: str) -> str:
    """Translate any alias (or canonical name itself) → canonical category name.

    Raises
    ------
    ValueError if the alias is unknown.
    """
    rows = _run_query(
        """
        SELECT c.name
        FROM category_aliases ca
        JOIN categories c ON c.id = ca.category_id
        WHERE LOWER(ca.alias) = LOWER(?)
        LIMIT 1;
        """,
        (alias,),
    )
    if rows:
        return rows[0][0]

    # Fall back to exact match on categories
    rows = _run_query(
        "SELECT name FROM categories WHERE LOWER(name) = LOWER(?) LIMIT 1;", (alias,)
    )
    if rows:
        return rows[0][0]

    raise ValueError(f"Unknown category/alias '{alias}'.")


# -- Period helpers ----------------------------------------------------------

def list_available_period_labels() -> List[str]:
    """Return the period labels that exist in the DB, ordered by id."""
    rows = _run_query("SELECT label FROM periods ORDER BY id;")
    return [r[0] for r in rows]


def _get_period_id(label: str) -> int:
    rows = _run_query("SELECT id FROM periods WHERE label = ? LIMIT 1;", (label,))
    if not rows:
        raise ValueError(f"Unknown period label '{label}'.")
    return int(rows[0][0])


# -- Commitment retrieval ----------------------------------------------------

def get_commitment_amount(category_or_alias: str, period_label: str) -> float:
    """Return the commitment amount (in millions) for a given category & period."""
    canonical_category = resolve_category_alias(category_or_alias)
    period_id = _get_period_id(period_label)

    rows = _run_query(
        """
        SELECT cm.amount
        FROM commitments cm
        JOIN categories c ON c.id = cm.category_id
        WHERE LOWER(c.name) = LOWER(?) AND cm.period_id = ?
        LIMIT 1;
        """,
        (canonical_category, period_id),
    )
    if not rows:
        raise ValueError(
            f"No commitment found for category '{canonical_category}' / period '{period_label}'."
        )
    return float(rows[0][0])


def get_total_commitment_for_category(category_or_alias: str) -> float:
    """Helper to directly fetch the *total* line for a category."""
    return get_commitment_amount(category_or_alias, "total")


# -- Convenience math helpers (may serve as distractors) ---------------------

def compute_period_percentage(category_or_alias: str, numerator_period: str, denominator_period: str = "total", round_to: int = 2) -> float:
    """Return (numerator_period / denominator_period)*100 rounded. Not mandatory."""
    num = get_commitment_amount(category_or_alias, numerator_period)
    denom = get_commitment_amount(category_or_alias, denominator_period)
    if denom == 0:
        raise ZeroDivisionError("Denominator commitment amount is zero.")
    return round((num / denom) * 100, round_to)


# -- Totally irrelevant helper (distractor) ----------------------------------

def get_fx_rate_for_year(currency: str, year: int) -> float:
    """Retrieve the FX rate for a currency/year pair (not useful for question)."""
    rows = _run_query(
        "SELECT rate FROM fx_rates WHERE currency = ? AND year = ? LIMIT 1;",
        (currency.upper(), year),
    )
    if not rows:
        raise ValueError(f"No FX data for {currency=} {year=}.")
    return float(rows[0][0])

