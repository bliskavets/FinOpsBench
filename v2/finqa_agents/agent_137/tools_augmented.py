"""tools_augmented.py – Extended toolset for the augmented synthetic environment
--------------------------------------------------------------------------
These tools sit *on top* of the more complex SQLite schema that is generated
by ``synthetic_db_generator_augmented.py``.  The API is intentionally richer
than what is strictly required so that an autonomous agent has to decide
what is useful and what is merely a distraction.

A correct reasoning chain to obtain the desired ratio could be:
  1. list_aliases_for_year(2016)   ➜ discover the alias "FX".
  2. resolve_alias_to_category("FX", 2016) ➜ "Foreign Exchange".
  3. get_receivable_value("Foreign Exchange", 2016, currency="USD").
  4. Repeat steps 2–3 for year 2015.
  5. compute_ratio(value_2016, value_2015).

The public surface deliberately breaks this into multiple atomic operations
so the agent must perform at least two hops (alias resolution ➜ data fetch)
per year before the ratio can be computed.
--------------------------------------------------------------------------
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Configuration – path to the SQLite DB can be overridden via ENV variable.
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools) – thin wrappers over SQL.
# ---------------------------------------------------------------------------

def _query_rows(sql: str, params: Tuple | None = None) -> List[Tuple]:
    """Return *all* rows for the supplied query."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params or ())
    rows = cur.fetchall()
    conn.close()
    return rows


def _query_scalar(sql: str, params: Tuple) -> any:
    """Return a single value (first column of first row)."""
    rows = _query_rows(sql, params)
    if not rows or rows[0][0] is None:
        raise ValueError("Requested data not found in synthetic database.")
    return rows[0][0]


# ---------------------------------------------------------------------------
# PUBLIC TOOLS – exposed to the agent.
# ---------------------------------------------------------------------------

def list_aliases_for_year(year: int) -> List[str]:
    """Return every *alias* that is defined for the given year.

    In the augmented DB, categories might be referred to by different aliases
    each year (e.g. "FX" instead of "Foreign Exchange").  These aliases are
    stored in the table ``yearly_category_alias``.
    """
    sql = """
        SELECT alias_name
        FROM yearly_category_alias
        WHERE year = ?
        ORDER BY alias_name;
    """
    return [row[0] for row in _query_rows(sql, (year,))]


def resolve_alias_to_category(alias: str, year: int) -> str:
    """Resolve a *year‐specific* alias (e.g. "FX") into its canonical category.

    Returns the official category *name* (e.g. "Foreign Exchange").  If the
    alias cannot be found for that year, an error is raised.
    """
    sql = """
        SELECT dc.name
        FROM yearly_category_alias AS yca
        JOIN derivative_categories AS dc ON dc.id = yca.category_id
        WHERE yca.year = ? AND LOWER(yca.alias_name) = LOWER(?)
        LIMIT 1;
    """
    return _query_scalar(sql, (year, alias))


def list_years_for_category(category_name: str) -> List[int]:
    """List all years for which *any* receivable is recorded for the category."""
    sql = """
        SELECT DISTINCT dr.year
        FROM derivative_receivables AS dr
        JOIN derivative_categories AS dc ON dc.id = dr.category_id
        WHERE LOWER(dc.name) = LOWER(?)
        ORDER BY dr.year;
    """
    return [row[0] for row in _query_rows(sql, (category_name,))]


def get_receivable_value(category_name: str, year: int, currency: str = "USD") -> float:
    """Return the receivable *value* (in millions) for a category & year.

    The function enforces a currency filter via the helper table
    ``currency_mapping`` so that an agent *could* run into rows quoted in EUR
    if it forgets to specify the correct currency.
    """
    sql = """
        SELECT dr.value_million
        FROM derivative_receivables AS dr
        JOIN derivative_categories  AS dc  ON dc.id = dr.category_id
        JOIN currency_mapping       AS cm  ON cm.receivable_id = dr.id
        WHERE LOWER(dc.name) = LOWER(?)
          AND dr.year       = ?
          AND UPPER(cm.currency_code) = UPPER(?)
        LIMIT 1;
    """
    return float(_query_scalar(sql, (category_name, year, currency)))


def compute_ratio(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute *numerator / denominator* rounded to ``decimals``."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; ratio undefined.")
    return round(numerator / denominator, decimals)


# ---------------------------------------------------------------------------
# EXTRA (Distractor) TOOLS – still public; may entice the agent to dead ends.
# ---------------------------------------------------------------------------

def list_asset_classes() -> List[str]:
    """Return all distinct *asset classes* present in the master category table."""
    sql = "SELECT DISTINCT asset_class FROM derivative_categories ORDER BY asset_class;"
    return [row[0] for row in _query_rows(sql)]


def get_top_n_receivables(year: int, n: int = 5) -> List[Tuple[str, float]]:
    """Return the *n* categories with the highest receivable values for a year.

    The returned list contains tuples ``(category_name, value_million)`` sorted
    in descending order of value.  It can be useful for exploratory analysis
    yet is *not* required for the target task.
    """
    sql = """
        SELECT dc.name, dr.value_million
        FROM derivative_receivables AS dr
        JOIN derivative_categories AS dc ON dc.id = dr.category_id
        JOIN currency_mapping      AS cm ON cm.receivable_id = dr.id
        WHERE dr.year = ? AND cm.currency_code = 'USD'
        ORDER BY dr.value_million DESC
        LIMIT ?;
    """
    return [(row[0], row[1]) for row in _query_rows(sql, (year, n))]


def convert_millions_to_billions(amount_million: float, decimals: int = 3) -> float:
    """Utility helper to convert values from millions into billions."""
    return round(amount_million / 1_000.0, decimals)
