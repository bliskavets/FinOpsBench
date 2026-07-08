"""tools_augmented.py

Augmented toolset for the synthetic finance environment.  All tools are thin
wrappers around the sqlite database produced by ``synthetic_db_generator_augmented``.
They intentionally expose only small, composable pieces of information so that
an agent has to chain several of them together to reach the correct answer.

* Every monetary amount is expressed in **thousands of USD**.
* All helper utilities that SHOULD NOT be called by an agent start with an
  underscore and therefore will not be exported.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional, Dict

_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not visible to the agent)
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database '{_DB_PATH}' not found. You must run the DB generator first."
        )
    return sqlite3.connect(str(_DB_PATH))


# ---------------------------------------------------------------------------
# Public tools – each function is deliberately low-level so that multiple tool
# calls are needed for a non-trivial query plan.
# ---------------------------------------------------------------------------

def list_available_schedules() -> List[str]:
    """Return the list of schedule names contained in the database."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM schedules ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_schedule_id(schedule_name: str) -> Optional[int]:
    """Return the primary-key ID for *schedule_name* or ``None`` if not found."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM schedules WHERE name = ?;", (schedule_name,))
        row = cur.fetchone()
        return row[0] if row else None


def get_year_range(start_year: int, end_year: int) -> List[int]:
    """Return a Python list of consecutive years, inclusive of both endpoints."""
    if start_year > end_year:
        start_year, end_year = end_year, start_year
    return list(range(start_year, end_year + 1))


def fetch_payments(schedule_id: int, years: List[int]) -> List[Tuple[int, int]]:
    """Fetch payment amounts for *schedule_id* restricted to *years*.

    Returns a list of ``(year, amount_thousands)`` tuples **only** for years
    that exist in the table.
    """
    if not years:
        return []
    placeholders = ",".join(["?"] * len(years))
    query = (
        f"SELECT year, amount_thousands "
        f"  FROM payment_entries "
        f" WHERE schedule_id = ? AND year IN ({placeholders}) "
        f" ORDER BY year;"
    )
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, (schedule_id, *years))
        return [(row[0], row[1]) for row in cur.fetchall()]


def extract_amounts(payments: List[Tuple[int, int]]) -> List[int]:
    """Utility to strip away the *year* column, returning only the amounts."""
    return [amt for _yr, amt in payments]


def calculate_total(amounts: List[int]) -> int:
    """Return the arithmetic sum of *amounts*.  Falls back to zero for empty list."""
    return sum(amounts)


# ---------------------------------------------------------------------------
# Distractor / nice-to-have tools (may mislead an unwary agent)
# ---------------------------------------------------------------------------

def get_schedule_description(schedule_name: str) -> Optional[str]:
    """Return the textual description for *schedule_name* (or ``None``)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT description FROM schedules WHERE name = ?;", (schedule_name,))
        row = cur.fetchone()
        return row[0] if row else None


def list_currency_rates(year: int) -> Dict[str, float]:
    """Return the FX rates stored for *year* (purely distractor data)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT currency, rate FROM currency_rates WHERE year = ?;", (year,))
        return {row[0]: row[1] for row in cur.fetchall()}


# ---------------------------------------------------------------------------
# Tool registry (some agent frameworks discover tools through this list)
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_schedules,
    get_schedule_id,
    get_year_range,
    fetch_payments,
    extract_amounts,
    calculate_total,
    # the following are additional / distractor tools
    get_schedule_description,
    list_currency_rates,
]

__all__ = [fn.__name__ for fn in TOOLS]
