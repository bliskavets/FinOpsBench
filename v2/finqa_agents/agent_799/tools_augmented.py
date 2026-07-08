"""Augmented toolset for the synthetic finance environment
-------------------------------------------------------
These helper functions expose a *richer* yet still abstract interface over the
augmented SQLite database produced by `synthetic_db_generator_augmented.py`.

The target question is unchanged:
    For how many common-stock shares did the company pay dividends in 2012
    (in millions)?

The *minimal* route to the answer now requires **four hops**:
    1. list_share_classes_for_year → discover "common" exists for 2012.
    2. get_total_dividends_millions → obtain aggregate cash amount (millions).
    3. list_dividend_declaration_ids → obtain declaration/record IDs.
    4. For each declaration id:
           get_dividend_rate_id           ↘
                                            get_dividend_rate_amount_usd → sum
    5. Compute shares = total / annual_per_share.

Several *distractor* tools are also provided (e.g., performance-index helpers).
An inattentive agent may waste calls on them.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection."""
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Dividend-related TOOLING (relevant to the correct path)
# ---------------------------------------------------------------------------

def list_share_classes_for_year(fiscal_year: int) -> List[str]:
    """Return all distinct share-classes that have *any* dividend declaration
    for the given fiscal year (e.g., ["common", "preferred"])."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT share_class
              FROM dividend_declarations
             WHERE fiscal_year = ?
             ORDER BY share_class
            """,
            (fiscal_year,),
        )
        classes = [row[0] for row in cur.fetchall()]
    if not classes:
        raise ValueError(f"No dividend declarations found for fiscal year {fiscal_year}.")
    return classes


def get_total_dividends_millions(fiscal_year: int, share_class: str) -> float:
    """Return the *aggregate* dividends (in millions USD) for the specified
    fiscal year and share class."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total_dividends_mn
              FROM dividend_aggregates
             WHERE fiscal_year = ? AND share_class = ?
            """,
            (fiscal_year, share_class),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No aggregate dividend entry for FY {fiscal_year}, share-class '{share_class}'."
        )
    return float(row[0])


def list_dividend_declaration_ids(fiscal_year: int, share_class: str) -> List[int]:
    """Return declaration IDs for the chosen year & share class (ordered by quarter)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT decl_id
              FROM dividend_declarations
             WHERE fiscal_year = ? AND share_class = ?
          ORDER BY quarter
            """,
            (fiscal_year, share_class),
        )
        ids = [int(r[0]) for r in cur.fetchall()]
    if not ids:
        raise ValueError(
            f"No dividend declarations for FY {fiscal_year}, share-class '{share_class}'."
        )
    return ids


def get_dividend_rate_id(declaration_id: int) -> int:
    """Given a declaration ID, return its foreign-key *rate_id*."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT rate_id FROM dividend_declarations WHERE decl_id = ?
            """,
            (declaration_id,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Declaration id {declaration_id} not found.")
    return int(row[0])


def get_dividend_rate_amount_usd(rate_id: int) -> float:
    """Return the *per-share* dividend amount (USD) referenced by rate_id."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount FROM dividend_rates
             WHERE rate_id = ? AND currency = 'USD'
            """,
            (rate_id,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Rate id {rate_id} not found or not USD-denominated.")
    return float(row[0])

# ---------------------------------------------------------------------------
# Distractor tools (performance indices)
# ---------------------------------------------------------------------------

def list_performance_indices() -> List[str]:
    """Return the names of all stock/industry indices present in the DB.
    Agents may be tempted to explore these, but they are irrelevant."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT DISTINCT index_name FROM performance_index_data ORDER BY index_name"
        )
        return [r[0] for r in cur.fetchall()]


def get_index_values(index_name: str, limit: int = 5) -> List[Tuple[str, float]]:
    """Return up to `limit` (date, value) rows for a given index – noise only."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT date, value
              FROM performance_index_data
             WHERE index_name = ?
          ORDER BY date DESC
             LIMIT ?
            """,
            (index_name, limit),
        )
        return [(row[0], float(row[1])) for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# Public re-exports
# ---------------------------------------------------------------------------
__all__ = [
    # Core dividend tools
    "list_share_classes_for_year",
    "get_total_dividends_millions",
    "list_dividend_declaration_ids",
    "get_dividend_rate_id",
    "get_dividend_rate_amount_usd",
    # Distractors
    "list_performance_indices",
    "get_index_values",
]
