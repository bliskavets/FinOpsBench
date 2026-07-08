"""tools_augmented.py
---------------------------------
An *augmented* toolbox that matches the richer, normalised schema created by
`synthetic_db_generator_augmented.py`.

The objective question remains:
    "What was the average aeronautics 2019 operating profit from 2013 to 2015?"

However, the surrounding environment is now noisier.  The following utilities
expose *granular*, composable actions so that an agent must perform multiple
steps – e.g. discover the correct business-segment identifier, resolve the
metric-code for "Operating profit", gather yearly values, then compute the
mean.

The tools purposely *do not* grant blanket SQL access.  Each helper has a
precise contract and conceals DB internals behind a small, human-friendly API.
Irrelevant but believable helpers are also included to increase the branching
factor.
"""

from __future__ import annotations

import contextlib
import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path("synthetic_finance.db")  # default output of the augmented generator

# ---------------------------------------------------------------------------
# Internal helper ------------------------------------------------------------
# ---------------------------------------------------------------------------


def _connect():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file not found at {_DB_PATH.resolve()}. Did you run the "
            "synthetic_db_generator_augmented script?"
        )
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Public tools available to the agent ---------------------------------------
# ---------------------------------------------------------------------------


def list_business_segments() -> List[str]:
    """Return the *names* of all business segments present in the database."""
    with contextlib.closing(_connect()) as conn, conn as cur:
        rows = cur.execute("SELECT name FROM business_segments").fetchall()
    return [row[0] for row in rows]


def get_segment_id(segment_name: str) -> int:
    """Translate a human readable *segment_name* into its internal identifier.

    Raises
    ------
    ValueError
        If the requested segment is not found.
    """
    with contextlib.closing(_connect()) as conn, conn as cur:
        row = cur.execute(
            "SELECT segment_id FROM business_segments WHERE name = ?",
            (segment_name,),
        ).fetchone()
    if row is None:
        raise ValueError(f"Unknown business segment: {segment_name}")
    return int(row[0])


def list_fiscal_years() -> List[int]:
    """Return all fiscal years for which *any* data exists (unsorted)."""
    with contextlib.closing(_connect()) as conn, conn as cur:
        rows = cur.execute("SELECT year FROM fiscal_years").fetchall()
    return [row[0] for row in rows]


def list_metric_names() -> List[str]:
    """Return the *human friendly* names of every metric in the DB."""
    with contextlib.closing(_connect()) as conn, conn as cur:
        rows = cur.execute("SELECT metric_name FROM metric_definitions").fetchall()
    return [row[0] for row in rows]


def resolve_metric_code(metric_keyword: str) -> str:
    """Return the *metric_code* whose *metric_name* contains the given keyword.

    Example
    -------
    >>> resolve_metric_code("Operating profit")
    'OPER_PROFIT'
    """
    keyword = f"%{metric_keyword.lower()}%"
    with contextlib.closing(_connect()) as conn, conn as cur:
        row = cur.execute(
            """
            SELECT metric_code
            FROM metric_definitions
            WHERE LOWER(metric_name) LIKE ?
            LIMIT 1
            """,
            (keyword,),
        ).fetchone()
    if row is None:
        raise ValueError(f"No metric matches keyword '{metric_keyword}'.")
    return row[0]


def get_metric_value(segment_id: int, year: int, metric_code: str) -> float:
    """Fetch a numeric *value* for a particular (segment, year, metric).

    Parameters
    ----------
    segment_id : int
        Internal identifier of the business segment.
    year : int
        Fiscal year of interest (e.g. 2015).
    metric_code : str
        Code such as 'OPER_PROFIT' or 'NET_SALES'.
    """
    with contextlib.closing(_connect()) as conn, conn as cur:
        row = cur.execute(
            """
            SELECT value
            FROM financial_metrics
            WHERE segment_id = ? AND year = ? AND metric_code = ?
            """,
            (segment_id, year, metric_code),
        ).fetchone()
    if row is None:
        raise ValueError(
            f"No value for (segment_id={segment_id}, year={year}, metric_code={metric_code})."
        )
    return float(row[0])


# ------------------------- Utility Math ------------------------------------

def calculate_average(numbers: List[float]) -> float:
    """Return the arithmetic mean of *numbers* rounded to one decimal place."""
    if not numbers:
        raise ValueError("Input list must contain at least one numeric value.")
    avg = sum(numbers) / len(numbers)
    return round(avg, 1)


# ------------------------- Distraction tools -------------------------------

def get_segment_description(segment_name: str) -> str:
    """Return the free-text description for *segment_name* (not useful here)."""
    with contextlib.closing(_connect()) as conn, conn as cur:
        row = cur.execute(
            "SELECT description FROM business_segments WHERE name = ?",
            (segment_name,),
        ).fetchone()
    if row is None:
        raise ValueError(f"Unknown segment '{segment_name}'.")
    return row[0]


# Export list for automatic discovery by agent wrappers ---------------------
__all__ = [
    "list_business_segments",
    "get_segment_id",
    "list_fiscal_years",
    "list_metric_names",
    "resolve_metric_code",
    "get_metric_value",
    "calculate_average",
    # distractions
    "get_segment_description",
]