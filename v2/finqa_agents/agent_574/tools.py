"""Collection of callable tools that an agent can invoke to retrieve
information from the synthetic finance database and perform basic numerical
operations.  Each tool is a plain Python function with a short
human-readable docstring.  The functions purposefully expose *small* pieces of
functionality so that a solution to the target question requires chaining
multiple calls (multi-hop reasoning).

All numeric values are expressed in millions of U.S. dollars unless noted
otherwise.
"""

from __future__ import annotations

import math
import sqlite3
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a SQLite connection to the synthetic finance database."""
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Database access tools (finance-domain semantics)
# ---------------------------------------------------------------------------

def get_commitment_amount(category: str, year: int) -> Optional[float]:
    """Return the disclosed *net unfunded credit commitment* amount for the
    given category and year.

    Parameters
    ----------
    category: str
        Commitment category, e.g. "commercial", "consumer", etc. (case‐insensitive).
    year: int
        Calendar year of interest.

    Returns
    -------
    float | None
        The amount (in millions) if the record exists, otherwise ``None``.
    """
    query = (
        "SELECT amount_millions FROM commitments "
        "WHERE lower(category) = lower(?) AND year = ? LIMIT 1"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (category, year))
        row = cur.fetchone()
        return float(row[0]) if row else None


# ---------------------------------------------------------------------------
# Numerical helper tools (generic maths – no finance logic)
# ---------------------------------------------------------------------------

def snap_down_to_quarter_million(value: float) -> float:
    """Return the largest number *≤ value* that is an exact 0.25 multiple.

    Corporate loan systems often carry balances in $0.25 million increments.
    Public disclosures round these values to the nearest whole million.  To
    "undo" the rounding one can move to the prior 0.25-multiple.  For typical
    cases this simply subtracts 0.75 from the reported figure (e.g. 10 875 →
    10 874.25).
    """
    # Convert to quarter-million units, floor, then convert back.
    quarters = math.floor(value * 4)  # count of $0.25M pieces
    return quarters / 4.0


def apply_percentage(value: float, pct: float) -> float:
    """Return *pct* percent of *value*.

    Example: ``apply_percentage(120, 25) → 30``.
    """
    return value * (pct / 100.0)


def round_to_1_decimal(value: float) -> float:
    """Round the given number to a single decimal place using conventional rounding."""
    return round(value, 1)


# Public export of tool names (helps some orchestration frameworks discover them)
__all__ = [
    "get_commitment_amount",
    "snap_down_to_quarter_million",
    "apply_percentage",
    "round_to_1_decimal",
]