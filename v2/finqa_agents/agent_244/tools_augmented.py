"""Augmented toolset for interacting with the more complex
synthetic_finance.db produced by `synthetic_db_generator_augmented.py`.

The relevant data live in a single table – `facility_counts(category,
subcategory, count)` – but the answer to the target question is spread
across three different rows:
    1. ("mills",       "containerboard",  4)
    2. ("corrugated",  "plants",          37)
    3. ("corrugated",  "sheet_plants",    7)

The public tools below purposely expose **partial** information so that
an agent must perform several hops (multiple tool calls followed by
simple arithmetic) to obtain the final answer.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_single_count(category: str, subcategory: str) -> Optional[int]:
    """Return the integer `count` stored for *(category, subcategory)*.
    If the tuple does not exist, return ``None``.
    """
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Have you generated it?"
        )

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT count
        FROM facility_counts
        WHERE category = ? AND subcategory = ?
        LIMIT 1
        """,
        (category, subcategory),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        return None
    return int(row[0])


def _query_all_subcategories(category: str) -> List[str]:
    """Return *all* subcategory names that belong to the given category."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Have you generated it?"
        )

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT DISTINCT subcategory
        FROM facility_counts
        WHERE category = ?
        ORDER BY subcategory
        """,
        (category,),
    )
    rows = cur.fetchall()
    conn.close()

    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Publicly exposed tools (usable by an agent)
# ---------------------------------------------------------------------------

def get_containerboard_mills_count() -> int:
    """Return the number of **containerboard mills** the company owns."""
    value = _query_single_count("mills", "containerboard")
    if value is None:
        raise ValueError("Containerboard mills count not found in database.")
    return value


def get_corrugated_plants_count() -> int:
    """Return the number of **corrugated plants** the company owns."""
    value = _query_single_count("corrugated", "plants")
    if value is None:
        raise ValueError("Corrugated plants count not found in database.")
    return value


def get_corrugated_sheet_plants_count() -> int:
    """Return the number of **corrugated sheet plants** the company owns."""
    value = _query_single_count("corrugated", "sheet_plants")
    if value is None:
        raise ValueError("Corrugated sheet-plants count not found in database.")
    return value


def list_corrugated_subcategories() -> List[str]:
    """List *all* subcategories recorded under the **corrugated** category.

    This is an exploratory / diagnostic helper; it is **not** required to
    solve the task but may guide an agent toward discovering which specific
    counts need to be fetched.
    """
    return _query_all_subcategories("corrugated")


def add_numbers(a: int, b: int) -> int:
    """Return the sum of two integers.

    Providing this as a tool forces one extra hop so that the agent must
    chain numerical reasoning rather than doing it silently.
    """
    return a + b


# A few *distractor* tools that look relevant but are not required -----------


def get_total_mills_count() -> int:  # Potential trap!
    """Return the *sum of counts for **all** mill subcategories*.
    Includes containerboard, kraft paper, specialty, etc.
    This is *not* the value asked in the question but may appear tempting.
    """
    subcats = _query_all_subcategories("mills")
    total = 0
    for sc in subcats:
        count = _query_single_count("mills", sc)
        total += count or 0
    return total


def get_warehouses_count() -> int:
    """Return count of corrugated warehouses (irrelevant to the answer)."""
    value = _query_single_count("corrugated", "warehouses")
    if value is None:
        raise ValueError("Warehouses count not found in database.")
    return value


# What do we explicitly export for agent usage?
__all__ = [
    "get_containerboard_mills_count",
    "get_corrugated_plants_count",
    "get_corrugated_sheet_plants_count",
    "list_corrugated_subcategories",
    "add_numbers",
    # Distractors
    "get_total_mills_count",
    "get_warehouses_count",
]