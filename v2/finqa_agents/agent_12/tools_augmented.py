"""tools_augmented.py – Toolset for the *augmented* synthetic finance DB
-----------------------------------------------------------------------
The goal of this module is to expose a richer – and intentionally more
granular – API surface to the agent so that answering even a seemingly
simple question requires stitching together multiple function calls.

Each public function is meant to be callable by an LLM-based agent via
`smolagents.ToolCallingAgent`.  No function gives the agent unfettered
SQL or file-system access; instead, each acts as a vetted abstraction
layer on top of the underlying SQLite database produced by
`synthetic_db_generator_augmented.py`.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple

###############################################################################
# Constants & internal helpers                                                #
###############################################################################

# NOTE: at runtime `correct_plan_augmented.py` **may** monkey-patch this path
# to an absolute location so we keep the simple relative default here.
DB_PATH = "synthetic_finance.db"


def _connect() -> sqlite3.Connection:  # pragma: no cover – trivial helper
    """Return *read-only* SQLite connection to the synthetic DB."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


###############################################################################
# Category-level helpers                                                      #
###############################################################################

def find_category_id(category_name: str) -> int:
    """Return the numerical ID for a given *category* name (case-insensitive).

    Example categories include “Reorganisation items”, “Interest expense”,
    etc.  If the category does not exist a `ValueError` is raised.
    """
    query = "SELECT category_id FROM categories WHERE LOWER(category_name) = LOWER(?)"
    with _connect() as conn:
        cur = conn.execute(query, (category_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown category: {category_name!r}")
        return row[0]


def list_categories() -> List[str]:
    """Return the list of all available high-level financial categories."""
    query = "SELECT category_name FROM categories ORDER BY LOWER(category_name)"
    with _connect() as conn:
        cur = conn.execute(query)
        return [r[0] for r in cur.fetchall()]


def get_category_total_by_id(category_id: int, fiscal_year: int) -> float:
    """Return the *total* dollar amount (in millions USD) for a category.

    This accesses the pre-computed subtotal stored in `category_totals`.
    """
    query = """
        SELECT total_mn_usd
        FROM category_totals
        WHERE category_id = ? AND fiscal_year = ?
    """
    with _connect() as conn:
        cur = conn.execute(query, (category_id, fiscal_year))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No subtotal found for category_id={category_id} in {fiscal_year}."
            )
        return row[0]


###############################################################################
# Line-item-level helpers                                                     #
###############################################################################

def find_line_item_id(item_name: str) -> int:
    """Return the unique ID associated with a specific disclosure *line item*.
    Matching is done case-insensitively.
    """
    query = "SELECT item_id FROM line_items WHERE LOWER(item_name) = LOWER(?)"
    with _connect() as conn:
        cur = conn.execute(query, (item_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown line item: {item_name!r}")
        return row[0]


def list_line_items_in_category(category_name: str) -> List[str]:
    """Enumerate all line items belonging to a specified *category*.

    This is handy for exploratory analysis when the agent only knows the
    high-level category but not the exact line-item wording.
    """
    cat_id = find_category_id(category_name)
    query = """
        SELECT item_name
        FROM line_items
        WHERE category_id = ?
        ORDER BY LOWER(item_name)
    """
    with _connect() as conn:
        cur = conn.execute(query, (cat_id,))
        return [r[0] for r in cur.fetchall()]


def get_item_amount_by_id(item_id: int, fiscal_year: int) -> float:
    """Fetch the *amount* (in millions USD) for a given line-item ID & year."""
    query = """
        SELECT amount_mn_usd
        FROM item_amounts
        WHERE item_id = ? AND fiscal_year = ?
    """
    with _connect() as conn:
        cur = conn.execute(query, (item_id, fiscal_year))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No amount found for item_id={item_id} in {fiscal_year}."
            )
        return row[0]


###############################################################################
# Distractor / noise tools                                                    #
###############################################################################

def get_fx_rate(currency_code: str) -> float:
    """Return the year-end spot FX rate (local-per-USD) for a currency.
    Purely *irrelevant* to the benchmark question; exists to mislead 😊."""
    query = "SELECT rate_vs_usd FROM fx_rates WHERE UPPER(currency) = UPPER(?)"
    with _connect() as conn:
        cur = conn.execute(query, (currency_code,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown currency code: {currency_code}")
        return row[0]


def list_currencies() -> List[str]:
    """Return all currency codes present in the FX table (noise helper)."""
    query = "SELECT currency FROM fx_rates ORDER BY currency"
    with _connect() as conn:
        cur = conn.execute(query)
        return [r[0] for r in cur.fetchall()]