"""tools_augmented.py

Extended toolset that works with the *augmented* synthetic_finance.db created by
`synthetic_db_generator_augmented.py`.

The DB schema is purposely normalised and contains distracting data.  The tools
below expose **abstract**, **human-readable** helpers instead of raw SQL so that
an agent must compose several calls to arrive at the final answer.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal helpers – NOT exposed to the agent directly
# ---------------------------------------------------------------------------
_DB_FILE = Path(__file__).parent / "synthetic_finance.db"


def _connect() -> sqlite3.Connection:  # pragma: no cover
    """Return a fresh connection to the local SQLite database."""
    return sqlite3.connect(_DB_FILE)


# ---------------------------------------------------------------------------
# Public tools – each function **is** a callable tool for an agent
# ---------------------------------------------------------------------------

# 1) Top-level discovery ------------------------------------------------------

def find_statement_id(year: int, statement_type: str) -> Optional[int]:
    """Locate the *statement_id* for the given year and statement type.

    Example: ``find_statement_id(2013, "reorganization")`` → 1 (or similar).
    Returns ``None`` when the record cannot be found.
    """
    q = """SELECT statement_id FROM statements
             WHERE year = ? AND LOWER(statement_type) = LOWER(?)"""
    with _connect() as conn:
        row = conn.execute(q, (year, statement_type)).fetchone()
    return row[0] if row else None


# 2) Statement-level helpers --------------------------------------------------

def get_statement_total_amount(statement_id: int) -> Optional[float]:
    """Return the *total_amount_millions* that was stored for a statement.

    The augmented schema keeps this figure in the parent *statements* row so an
    agent must fetch it explicitly instead of relying on a convenience tool
    that would otherwise bypass this step.
    """
    q = "SELECT total_amount_millions FROM statements WHERE statement_id = ?"
    with _connect() as conn:
        row = conn.execute(q, (statement_id,)).fetchone()
    return row[0] if row else None


def list_categories_in_statement(statement_id: int) -> List[str]:
    """Enumerate every cost category recorded within the specified statement."""
    q = (
        "SELECT c.name "
        "FROM statement_categories sc "
        "JOIN categories c ON c.category_id = sc.category_id "
        "WHERE sc.statement_id = ?"
    )
    with _connect() as conn:
        rows = conn.execute(q, (statement_id,)).fetchall()
    return [r[0] for r in rows]


# 3) Category-specific helpers ----------------------------------------------

def get_category_amount_within_statement(statement_id: int, category_name: str) -> Optional[float]:
    """Return the dollar amount (in millions) booked for *category_name* **within
    the provided statement**.
    """
    q = (
        "SELECT sc.amount_millions "
        "FROM statement_categories sc "
        "JOIN categories c ON c.category_id = sc.category_id "
        "WHERE sc.statement_id = ? AND LOWER(c.name) = LOWER(?)"
    )
    with _connect() as conn:
        row = conn.execute(q, (statement_id, category_name)).fetchone()
    return row[0] if row else None


# 4) Generic math helper ------------------------------------------------------

def calculate_percentage(part: float, whole: float) -> str:
    """Return ``part / whole`` expressed as a percentage with one decimal place.

    Example: ``calculate_percentage(199, 2640)`` → "7.5%".
    """
    if whole == 0:
        raise ValueError("Cannot compute a percentage with a zero denominator.")
    return f"{(part / whole) * 100:.1f}%"


# ---------------------------------------------------------------------------
# Distractor / supplementary tools – *look* useful but are irrelevant --------
# ---------------------------------------------------------------------------

def get_operating_metric(year: int, metric_name: str) -> Optional[float]:
    """Fetch an operating metric such as *available_seat_miles* for a year.
    This tool exists purely as a decoy and is **not** required to answer the
    re-organisation fee question.
    """
    q = "SELECT value FROM operating_metrics WHERE year = ? AND LOWER(metric) = LOWER(?)"
    with _connect() as conn:
        row = conn.execute(q, (year, metric_name)).fetchone()
    return row[0] if row else None


def get_global_category_total(year: int, category_name: str) -> Optional[float]:
    """Sum *category_name* amounts across *all* statement types for the year.

    This aggregation can mislead an agent into using the wrong denominator if
    they do not isolate the re-organisation statement.
    """
    q = (
        "SELECT SUM(sc.amount_millions) "
        "FROM statement_categories sc "
        "JOIN statements s ON s.statement_id = sc.statement_id "
        "JOIN categories c  ON c.category_id = sc.category_id "
        "WHERE s.year = ? AND LOWER(c.name) = LOWER(?)"
    )
    with _connect() as conn:
        row = conn.execute(q, (year, category_name)).fetchone()
    return row[0] if row and row[0] is not None else None
