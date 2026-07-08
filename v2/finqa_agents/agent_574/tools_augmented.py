"""tools_augmented.py

Expanded tool-set built on top of the *augmented* synthetic finance database.
The collection deliberately slices functionality into small, narrowly-scoped
utilities so that deriving the target answer requires chaining several calls.
Some extra, irrelevant helpers are exposed to raise the overall search space.

All monetary amounts are expressed in *millions of U.S. dollars* unless noted
otherwise.
"""
from __future__ import annotations

import math
import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal helpers (NOT part of the public tool API)
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a SQLite connection to the augmented synthetic finance DB."""
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Finance-domain data access tools
# ---------------------------------------------------------------------------

def lookup_category_id(category_name: str) -> Optional[int]:
    """Return the primary-key identifier for a commitment *category*.

    This helper exists mainly to illustrate that category labels are stored in
    a reference table separate from the fact table.
    """
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT id FROM categories WHERE lower(name)=lower(?) LIMIT 1",
            (category_name,),
        ).fetchone()
        return int(row[0]) if row else None


def get_reported_commitment_amount(category: str, year: int) -> Optional[float]:
    """Return the *publicly reported* (whole-million rounded) amount for the
    specified category and fiscal year.
    """
    sql = (
        """
        SELECT ce.amount_millions_reported
        FROM commitment_entries ce
        JOIN categories c   ON c.id   = ce.category_id
        JOIN fiscal_years y ON y.id   = ce.year_id
        WHERE lower(c.name)=lower(?) AND y.year = ?
        LIMIT 1
        """
    )
    with _get_connection() as conn:
        row = conn.execute(sql, (category, year)).fetchone()
        return float(row[0]) if row else None


# ---------------------------------------------------------------------------
# Generic numerical helpers
# ---------------------------------------------------------------------------

def snap_down_to_quarter_million(value: float) -> float:
    """Undo whole-million rounding by snapping *down* to the nearest $0.25-million.

    Example: ``snap_down_to_quarter_million(10_875) → 10_874.25``.
    """
    quarters = math.floor(value * 4)  # number of quarter-million units
    return quarters / 4.0


def get_home_equity_share_pct() -> float:
    """Return the percentage share that *consumer home-equity lines* represent of
    total consumer unfunded credit commitments.  The 2007 disclosure states
    the proportion is 80 %."""
    return 80.0


def apply_percentage(value: float, pct: float) -> float:
    """Return *pct* percent of *value* (``pct`` expressed as a real percentage).
    """
    return value * (pct / 100.0)


def round_to_single_decimal(value: float) -> float:
    """Round the supplied number to one decimal place using standard rounding."""
    return round(value, 1)

# ---------------------------------------------------------------------------
# Distractor / supplementary utilities (not needed for the canonical plan)
# ---------------------------------------------------------------------------

def list_commitment_categories() -> List[str]:
    """Return an alphabetised list of all commitment categories present in the DB."""
    with _get_connection() as conn:
        rows = conn.execute("SELECT name FROM categories ORDER BY name").fetchall()
        return [r[0] for r in rows]


def get_average_reported_commitment(category: str, start_year: int, end_year: int) -> Optional[float]:
    """Return the *average* reported commitment for *category* across the supplied
    inclusive year range.  Primarily a red-herring for the agent."""
    sql = (
        """
        SELECT AVG(ce.amount_millions_reported)
        FROM commitment_entries ce
        JOIN categories c   ON c.id = ce.category_id
        JOIN fiscal_years y ON y.id = ce.year_id
        WHERE lower(c.name)=lower(?) AND y.year BETWEEN ? AND ?
        """
    )
    with _get_connection() as conn:
        row = conn.execute(sql, (category, start_year, end_year)).fetchone()
        return float(row[0]) if row and row[0] is not None else None


# ---------------------------------------------------------------------------
# Public export list (helps some orchestration frameworks discover tools)
# ---------------------------------------------------------------------------
__all__ = [
    # Core path tools
    "lookup_category_id",
    "get_reported_commitment_amount",
    "snap_down_to_quarter_million",
    "get_home_equity_share_pct",
    "apply_percentage",
    "round_to_single_decimal",
    # Extras / distractors
    "list_commitment_categories",
    "get_average_reported_commitment",
]
