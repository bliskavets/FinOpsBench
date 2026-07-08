"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the domain-specific functions defined in *tools_augmented.py* as
smolagents-compatible tools so that `agent_runner.py` can build a
ToolCallingAgent with them.

The wrapper merely:
1. Makes sure the SQLite database expected by the toolset exists (and is
   the *augmented* version).
2. Decorates every public helper from *tools_augmented.py* with
   `@smolagents.tools.tool` so that JSON schemas are auto-generated.
3. Collects the resulting Tool objects into the public constant `TOOLS`.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Optional

from synthetic_db_generator_augmented import create_database as _create_augmented_db

DB_PATH = "synthetic_finance.db"  # Must stay in sync with tools_augmented.py

# ---------------------------------------------------------------------------
# Ensure the augmented SQLite DB is present (or upgrade if an old schema is
# found).  We perform the same lightweight check used elsewhere: look for the
# table *commitment_categories*, which only exists in the augmented schema.
# ---------------------------------------------------------------------------

def _ensure_database() -> None:
    if not os.path.exists(DB_PATH):  # No DB at all → build from scratch
        _create_augmented_db(DB_PATH)
        return

    needs_upgrade = False
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='commitment_categories';"
            )
            needs_upgrade = cur.fetchone() is None  # Absence ⇒ simple schema
    except sqlite3.DatabaseError:
        # Corrupted file or not a SQLite DB
        needs_upgrade = True

    if needs_upgrade:
        _create_augmented_db(DB_PATH)


_ensure_database()

# ---------------------------------------------------------------------------
# Import the raw functions from tools_augmented.py and wrap them for
# smolagents.  Each wrapper’s docstring is intentionally explicit so that the
# LLM receives perfect tool descriptions.
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # noqa: E402
from tools_augmented import (  # noqa: E402, isort: skip
    list_commitment_categories as _list_commitment_categories,
    list_year_groups as _list_year_groups,
    get_amount_for_category_and_year_group as _get_amount_for_category_and_year_group,
    get_explicit_total_amount as _get_explicit_total_amount,
    aggregate_amount_across_years as _aggregate_amount_across_years,
    calculate_percentage as _calculate_percentage,
    list_available_sectors as _list_available_sectors,
    get_sector_projected_commitments as _get_sector_projected_commitments,
)

# ---------------------------------------------------------------------------
# Tool wrappers
# ---------------------------------------------------------------------------


@_make_tool
def list_commitment_categories() -> List[str]:
    """Return every commitment-category name present in the database.

    Returns:
        A list of category names sorted alphabetically.
    """

    return _list_commitment_categories()


@_make_tool
def list_year_groups() -> List[str]:
    """Return the maturity-bucket labels (e.g. "2012", "total").

    Returns:
        A list of year-group labels ordered by their identifier.
    """

    return _list_year_groups()


@_make_tool
def get_amount_for_category_and_year_group(category: str, year_group: str) -> Optional[float]:
    """Return the disclosed amount for *category* in *year_group*.

    Args:
        category: Commitment-category name (case-insensitive).
        year_group: Maturity bucket label (e.g. "2013-14", "total").

    Returns:
        The amount (in millions of USD) if available, otherwise ``None``.
    """

    return _get_amount_for_category_and_year_group(category, year_group)


@_make_tool
def get_explicit_total_amount(category: str) -> float:
    """Return the value stored in the special "total" bucket for *category*.

    Args:
        category: Commitment-category name.

    Returns:
        The grand-total amount (millions of USD) for that category.
    """

    return _get_explicit_total_amount(category)


@_make_tool
def aggregate_amount_across_years(category: str, include_later: bool = True) -> float:
    """Sum individual maturity buckets for *category* (excluding the "total" row).

    Args:
        category: Commitment-category name.
        include_later: Whether to include the bucket labelled "later".

    Returns:
        The aggregated amount in millions of USD.
    """

    return _aggregate_amount_across_years(category, include_later)


@_make_tool
def calculate_percentage(part: float, whole: float, rounding: int = 0) -> str:
    """Format ``part / whole`` as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value.
        rounding: Number of decimal places to keep (0 ⇒ nearest integer).

    Returns:
        A string like "46%" or "46.3%".
    """

    return _calculate_percentage(part, whole, rounding)


# ---------------------------------------------------------------------------
# Intentional distractor utilities – present in tools_augmented.py but not
# required for the optimal reasoning path.  Still exposed for completeness.
# ---------------------------------------------------------------------------


@_make_tool
def list_available_sectors() -> List[str]:
    """Return the economic sectors recorded in the *sector_commitments* table.

    Returns:
        A list of sector names (irrelevant for the main task).
    """

    return _list_available_sectors()


@_make_tool
def get_sector_projected_commitments(sector: str) -> float:
    """Return projected commitments for *sector* (decoy information).

    Args:
        sector: Sector name (case-insensitive).

    Returns:
        Projected amount in millions of USD.
    """

    return _get_sector_projected_commitments(sector)


# ---------------------------------------------------------------------------
# Public constant consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_commitment_categories,
    list_year_groups,
    get_amount_for_category_and_year_group,
    get_explicit_total_amount,
    aggregate_amount_across_years,
    calculate_percentage,
    # Distractors -----------------------------------------------------------
    list_available_sectors,
    get_sector_projected_commitments,
]