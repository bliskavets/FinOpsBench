"""tools_augmented.py

A richer collection of *tool* abstractions that sit on top of the
augmented synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

The tools deliberately expose *granular* information (mostly at the
quarter-level) so that answering questions about annual figures or the
number of shares outstanding requires the reasoning model to compose
multiple tool calls (e.g., summing four quarters to obtain a yearly
value, then dividing two annual aggregates, etc.).  Some additional
functions surface data that are *irrelevant* to the target question in
order to increase the search space.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Tuple, Optional

DB_PATH_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internals – thin SQL helpers (NOT exposed as tools to the agent)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple, db_path: str) -> List[Tuple]:
    """Run a SELECT returning *many* rows."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple, db_path: str) -> Optional[Tuple]:
    """Run a SELECT that should return zero/one row."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# Exposed TOOLS
# ---------------------------------------------------------------------------

# NOTE: The docstrings are intentionally *agent-facing*; they will be
# displayed to the LLM through the smol-agents library.


def list_years_with_dividend_data(db_path: str = DB_PATH_DEFAULT) -> List[int]:
    """Return a sorted list of fiscal years for which any dividend data (rates or payments) exist."""
    rows = _fetchall(
        """
        SELECT DISTINCT year FROM (
            SELECT year FROM dividend_rates
            UNION
            SELECT year FROM dividend_payments
        ) ORDER BY year;
        """,
        tuple(),
        db_path,
    )
    return [r[0] for r in rows]


def get_quarterly_dividend_rates(year: int, db_path: str = DB_PATH_DEFAULT) -> List[Dict[str, float]]:
    """Retrieve the per-share dividend (USD) declared for each quarter in *year*.

    Returns a list like:
        [{"quarter": 1, "amount_per_share": 0.27}, ...]
    The list is ordered by quarter ascending.
    """
    rows = _fetchall(
        "SELECT quarter, amount_per_share FROM dividend_rates WHERE year = ? ORDER BY quarter;",
        (year,),
        db_path,
    )
    return [{"quarter": q, "amount_per_share": amt} for q, amt in rows]


def get_quarterly_dividend_payments(year: int, db_path: str = DB_PATH_DEFAULT) -> List[Dict[str, float]]:
    """Retrieve the *total cash paid* (USD millions) for each quarter in *year*.

    Returns a list like:
        [{"quarter": 1, "total_amount_millions": 42.0}, ...]
    """
    rows = _fetchall(
        "SELECT quarter, total_amount_millions FROM dividend_payments WHERE year = ? ORDER BY quarter;",
        (year,),
        db_path,
    )
    return [{"quarter": q, "total_amount_millions": amt} for q, amt in rows]


def get_dividend_rate(year: int, quarter: int, db_path: str = DB_PATH_DEFAULT) -> Optional[float]:
    """Return the per-share dividend (USD) for a specific *year* and *quarter*.
    If the requested (year, quarter) pair does not exist, returns *None*."""
    row = _fetchone(
        "SELECT amount_per_share FROM dividend_rates WHERE year = ? AND quarter = ?;",
        (year, quarter),
        db_path,
    )
    return None if row is None else row[0]


def get_dividend_payment(year: int, quarter: int, db_path: str = DB_PATH_DEFAULT) -> Optional[float]:
    """Return the total cash dividend paid (USD millions) for a specific *year* and *quarter*."""
    row = _fetchone(
        "SELECT total_amount_millions FROM dividend_payments WHERE year = ? AND quarter = ?;",
        (year, quarter),
        db_path,
    )
    return None if row is None else row[0]

# ----------------------- Distractor / Noise Tools -------------------------


def list_corporate_actions(year: int | None = None, db_path: str = DB_PATH_DEFAULT) -> List[Dict[str, str]]:
    """Return a list of corporate actions optionally filtered by *year*.

    Each dictionary contains:
        {"date": "YYYY-MM-DD", "type": "...", "notes": "..."}
    This information is *not* directly required for computing dividend-based
    share counts, but may still be relevant for broader corporate analysis.
    """
    if year is None:
        query = "SELECT action_date, action_type, notes FROM corporate_actions ORDER BY action_date;"
        params: Tuple = tuple()
    else:
        query = "SELECT action_date, action_type, notes FROM corporate_actions WHERE substr(action_date, 1, 4) = ? ORDER BY action_date;"
        params = (str(year),)

    rows = _fetchall(query, params, db_path)
    return [{"date": d, "type": t, "notes": n} for d, t, n in rows]


# ---------------------------------------------------------------------------
# Handy utility (non-tool) – internally useful for tests or plans
# ---------------------------------------------------------------------------

def _aggregate(values: List[float]) -> Optional[float]:
    """Return sum(values) if *values* is non-empty, else None."""
    return None if not values else sum(values)
