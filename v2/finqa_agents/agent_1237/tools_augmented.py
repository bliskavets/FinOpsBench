#!/usr/bin/env python3
"""
tools_augmented.py

A richer set of helper functions ("tools") that operate on the *augmented*
SQLite database produced by `synthetic_db_generator_augmented.py`.

The goal is to make an agent combine several tool calls – ideally in more than
one hop – in order to arrive at the correct answer for the benchmark question:

    "what is the ratio of the professional fees to the other fees?"

The critical information lives in the `(category = "reorganization", year =
2013)` slice of the `financial_items` table, but the database contains many
unrelated rows that may serve as distractors.

The tools are therefore designed with the following considerations:

1.  No single call reveals the full answer.
2.  The *minimal* successful path requires at least two hops
    (discover/identify ➜ retrieve amounts ➜ compute ratio).
3.  Additional functions expose irrelevant-but-plausible information that can
    mislead a shallow strategy.

All monetary figures are expressed in *millions of U.S. dollars*.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Locate the database.  Users can override the default via the
# FINANCE_DB_PATH environment variable – handy when running tests that create
# a temporary DB in a different location.
# ---------------------------------------------------------------------------
DEFAULT_DB_FILENAME = "synthetic_finance.db"
DB_PATH = Path(os.getenv("FINANCE_DB_PATH", DEFAULT_DB_FILENAME))


# ---------------------------------------------------------------------------
# Internal utility for creating short-lived SQLite connections.
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at '{DB_PATH.resolve()}', but the file does not exist."
        )
    # NOTE: `detect_types` flag keeps type handling trivial; we only store REAL.
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Public tools that an agent may import and call.
# ---------------------------------------------------------------------------

def list_categories() -> List[str]:
    """Return all distinct *category names* present in the database.

    Discovery step #1 – an agent can inspect which high-level data buckets
    exist (e.g. "reorganization", "marketing", "operating_expenses", …).
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT category_name FROM categories ORDER BY category_name ASC;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def list_years_for_category(category_name: str) -> List[int]:
    """Given a *category*, list all fiscal years for which numeric data exists."""
    if not category_name:
        return []
    cat = category_name.strip().lower()
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fy.year
              FROM fiscal_years AS fy
              JOIN financial_items AS fi ON fi.year_id = fy.id
              JOIN categories      AS c  ON c.id  = fi.category_id
             WHERE LOWER(c.category_name) = ?
          GROUP BY fy.year
          ORDER BY fy.year ASC;
            """,
            (cat,),
        )
        rows = cur.fetchall()
    return [int(row[0]) for row in rows]


def list_items_for_category_year(category_name: str, year: int) -> List[str]:
    """List all *item names* available for the given (category, year) pair."""
    if not category_name:
        return []
    cat = category_name.strip().lower()
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT fi.item_name
              FROM financial_items AS fi
              JOIN categories AS c ON c.id = fi.category_id
              JOIN fiscal_years AS fy ON fy.id = fi.year_id
             WHERE LOWER(c.category_name) = ?
               AND fy.year = ?
             ORDER BY fi.item_name ASC;
            """,
            (cat, year),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_amount_for_item(category_name: str, year: int, item_name: str) -> Optional[float]:
    """Return the *amount* (in millions USD) for an exact (category, year, item).

    The match is case-insensitive for both `category_name` and `item_name`.
    Returns ``None`` if no such record exists.
    """
    if not (category_name and item_name):
        return None
    cat = category_name.strip().lower()
    item = item_name.strip().lower()
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fi.amount_mn
              FROM financial_items AS fi
              JOIN categories AS c  ON c.id  = fi.category_id
              JOIN fiscal_years AS fy ON fy.id = fi.year_id
             WHERE LOWER(c.category_name) = ?
               AND fy.year = ?
               AND LOWER(fi.item_name) = ?
             LIMIT 1;
            """,
            (cat, year, item),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# EXTRA / DISTRACTOR TOOLS
# ---------------------------------------------------------------------------

def get_total_amount_for_category_year(category_name: str, year: int) -> Optional[float]:
    """Return the *total* amount for **all** items within a (category, year).

    This tool is *not* required for the benchmark task, but an agent may try
    to use it as a shortcut and will need to realise that the resulting number
    (e.g. 2640 for reorganisation 2013) is not sufficient to compute a ratio.
    """
    if not category_name:
        return None
    cat = category_name.strip().lower()
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(fi.amount_mn)
              FROM financial_items AS fi
              JOIN categories AS c  ON c.id  = fi.category_id
              JOIN fiscal_years AS fy ON fy.id = fi.year_id
             WHERE LOWER(c.category_name) = ?
               AND fy.year = ?;
            """,
            (cat, year),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_random_marketing_spend(year: int) -> Optional[float]:
    """Return *one random* marketing spend line for the given year.

    Purely a distractor; unrelated to the correct computation.
    """
    import random  # local import – only needed here

    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fi.amount_mn
              FROM financial_items AS fi
              JOIN categories AS c  ON c.id = fi.category_id
              JOIN fiscal_years AS fy ON fy.id = fi.year_id
             WHERE LOWER(c.category_name) = 'marketing'
               AND fy.year = ?;
            """,
            (year,),
        )
        rows = [row[0] for row in cur.fetchall()]
    if not rows:
        return None
    return float(random.choice(rows))


# ---------------------------------------------------------------------------
# Public export list – libraries such as `smol-agents` rely on `__all__` to
# detect available tools.
# ---------------------------------------------------------------------------
__all__ = [
    # Core tools required for the shortest correct path
    "list_categories",
    "list_years_for_category",
    "list_items_for_category_year",
    "get_amount_for_item",
    # Additional (distractor) helpers
    "get_total_amount_for_category_year",
    "get_random_marketing_spend",
]