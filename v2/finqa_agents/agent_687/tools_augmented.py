"""
Augmented set of tools for the *star–schema* synthetic_finance.db
=================================================================
These abstractions sit *on top* of the augmented database produced by
`synthetic_db_generator_augmented.py`.  They are intentionally designed so that
an agent has to chain **multiple** tool calls to arrive at the final answer.

Key design principles
---------------------
1. *Indirection*:  To obtain a numeric value the agent must first discover the
   right `metric_code` (e.g. "NG_MKT") through a search-style tool and then use
   a dedicated numeric-fetch tool.
2. *Decoys*:  The search tool will return more than one possible match so that
   the agent must reason which metric is relevant.
3. *Separation of concerns*:  The mathematical calculation (percentage change)
   is provided as a *stand-alone* utility tool; the agent must explicitly pipe
   numbers into it.

All tools are **pure functions** and expose no raw SQL to the agent.
"""
from __future__ import annotations

import sqlite3
import re
from pathlib import Path
from typing import List, Dict

# ---------------------------------------------------------------------------
# Location of the augmented database
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers (NOT exported)
# ---------------------------------------------------------------------------

def _ensure_db_exists():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH}. Run synthetic_db_generator_augmented.py first."
        )


def _fetch_one(query: str, params: tuple) -> tuple | None:
    _ensure_db_exists()
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    _ensure_db_exists()
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------


def search_metric_descriptions(keyword: str) -> List[Dict[str, str]]:
    """Search for metrics whose *description* contains the given keyword.

    The search is case-insensitive and returns a list of dictionaries with
    three keys: ``metric_code``, ``description`` and ``unit``.

    Example
    -------
    >>> search_metric_descriptions("marketed")
    [{'metric_code': 'NG_MKT', 'description': 'Natural gas marketed', 'unit': 'Bcf'}]
    """
    # Simple LIKE query for case-insensitive match
    pattern = f"%{keyword.lower()}%"
    rows = _fetch_all(
        """
        SELECT metric_code, description, unit
        FROM dim_metric
        WHERE LOWER(description) LIKE ?
        ORDER BY metric_code
        """,
        (pattern,),
    )
    return [
        {"metric_code": code, "description": desc, "unit": unit}
        for code, desc, unit in rows
    ]


def get_metric_value(metric_code: str, year: int) -> float:
    """Return the *value* for the specified metric and year.

    The metric must be referenced by its *metric_code* (e.g., "NG_MKT").  The
    function transparently resolves the internal dimension keys before fetching
    the fact table entry.
    """
    # Resolve year_id
    row = _fetch_one("SELECT id FROM dim_year WHERE year = ?", (year,))
    if row is None:
        raise ValueError(f"Year {year} not present in database.")
    year_id = row[0]

    # Resolve metric_id
    row = _fetch_one(
        "SELECT id FROM dim_metric WHERE metric_code = ?", (metric_code,)
    )
    if row is None:
        raise ValueError(f"Metric code '{metric_code}' not found.")
    metric_id = row[0]

    # Fetch fact value
    row = _fetch_one(
        """SELECT value FROM fact_energy_metric
            WHERE year_id = ? AND metric_id = ?""",
        (year_id, metric_id),
    )
    if row is None:
        raise ValueError(
            f"No value for metric '{metric_code}' in year {year}.")
    return row[0]


def list_available_years() -> List[int]:
    """Return a sorted list of all calendar years present in the database."""
    rows = _fetch_all("SELECT year FROM dim_year ORDER BY year")
    return [r[0] for r in rows]


def list_metric_codes() -> List[str]:
    """Return all *metric_code* strings available in the metric dimension."""
    rows = _fetch_all("SELECT metric_code FROM dim_metric ORDER BY metric_code")
    return [r[0] for r in rows]


def calculate_percentage_change(original_value: float, new_value: float) -> str:
    """Calculate the percentage change from *original_value* to *new_value*.

    The result is rounded to the nearest integer and formatted with a trailing
    percent sign.  A leading plus sign is added for positive changes to make
    the direction explicit.
    """
    if original_value == 0:
        raise ValueError("Original value cannot be zero when computing percentage change.")

    pct = (new_value - original_value) / original_value * 100.0
    pct_rounded = int(round(pct))
    if pct_rounded > 0:
        return f"+{pct_rounded}%"
    else:
        return f"{pct_rounded}%"


# ---------------------------------------------------------------------------
# What tools are exposed to the agent?
# ---------------------------------------------------------------------------
__all__: List[str] = [
    "search_metric_descriptions",
    "get_metric_value",
    "list_available_years",
    "list_metric_codes",
    "calculate_percentage_change",
]  # noqa: E501
