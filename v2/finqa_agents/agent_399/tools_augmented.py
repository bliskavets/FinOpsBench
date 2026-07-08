"""tools_augmented.py
Augmented toolset that operates on the *augmented* synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

The goal of these helpers is to expose narrowly-scoped, human-readable
functions that an autonomous agent can chain together to obtain the answer to
our target question *without* ever touching raw SQL.  The interface is a bit
richer than in the basic environment so that the reasoning path becomes a
multi-hop exercise.

Key points:
1.  Dividend information is now split across multiple payment rows and payment
    types.  The agent must first fetch the *individual* cash-dividend payments
    for a venture + year, then aggregate (e.g. by calling `sum_values`).
2.  Distraction tools and data are provided (e.g. `get_exchange_rate`) that are
    *irrelevant* to the final answer yet plausible enough to lure a careless
    policy.
3.  A generic arithmetic helper (`calculate_percentage_growth`) is still
    exposed so that the agent can finish the job after it derives the 2009 and
    2010 totals.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Set

# ---------------------------------------------------------------------------
# Internal helpers – not exposed as tools
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

def _connect():
    """Return *new* sqlite3 connection to the augmented DB."""
    return sqlite3.connect(_DB_PATH.as_posix())

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (these will be inspected by the agent framework)
# ---------------------------------------------------------------------------

def list_ventures() -> List[str]:
    """Return an alphabetically-sorted list of all venture *names* present in the DB."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM ventures ORDER BY name ASC;")
        ventures = [row[0] for row in cur.fetchall()]
    return ventures


def list_dividend_years_for_venture(venture_name: str, payment_type: str = "cash") -> List[int]:
    """List every fiscal year in which the specified venture issued the given payment_type.

    Args:
        venture_name: Exact venture name as stored in the DB (case-sensitive).
        payment_type: One of the supported payment types, e.g. "cash", "stock".

    Returns:
        Sorted list of integer years.  If the venture does not exist or if no
        matching rows are found, an empty list is returned.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT venture_id FROM ventures WHERE name=?;", (venture_name,))
        row = cur.fetchone()
        if row is None:
            return []
        venture_id = row[0]
        cur.execute(
            """
            SELECT DISTINCT year FROM dividend_payments
            WHERE venture_id=? AND payment_type=?
            ORDER BY year ASC;
            """,
            (venture_id, payment_type),
        )
        years = [r[0] for r in cur.fetchall()]
    return years


def get_cash_dividend_payments(venture_name: str, year: int) -> List[float]:
    """Retrieve *all* cash-dividend payment *amounts* for `venture_name` in `year`.

    Example return value: [30.8, 25.2]
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT venture_id FROM ventures WHERE name=?;", (venture_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown venture: {venture_name}")
        venture_id = row[0]
        cur.execute(
            """
            SELECT amount_musd FROM dividend_payments
            WHERE venture_id=? AND year=? AND payment_type='cash'
            ORDER BY payment_id ASC;
            """,
            (venture_id, year),
        )
        amounts = [float(r[0]) for r in cur.fetchall()]
    return amounts


def sum_values(numbers: List[float]) -> float:
    """Utility wrapper around Python's built-in sum for use as a separate tool."""
    return float(sum(numbers))


def calculate_percentage_growth(old_value: float, new_value: float) -> float:
    """Compute percentage growth from `old_value` -> `new_value`.

    Formula: ((new_value − old_value) / old_value) × 100
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage growth.")
    return ((new_value - old_value) / old_value) * 100.0

# ---------------------------------------------------------------------------
# Distraction / decoy tools (not needed for the real solution)
# ---------------------------------------------------------------------------

def list_payment_types(venture_name: str, year: int) -> Set[str]:
    """Return the set of distinct payment types the venture issued in the given year."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT venture_id FROM ventures WHERE name=?;", (venture_name,))
        r = cur.fetchone()
        if r is None:
            return set()
        venture_id = r[0]
        cur.execute(
            "SELECT DISTINCT payment_type FROM dividend_payments WHERE venture_id=? AND year=?;",
            (venture_id, year),
        )
        types = {row[0] for row in cur.fetchall()}
    return types


def get_exchange_rate(year: int, currency: str) -> float:
    """Return the USD exchange rate for a given currency & year (noise only)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT usd_rate FROM exchange_rates WHERE year=? AND currency=?;",
            (year, currency),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("No exchange-rate data available for the specified inputs.")
    return float(row[0])
