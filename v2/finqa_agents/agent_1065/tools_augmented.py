import os
import sqlite3
from typing import List, Tuple, Dict, Any

"""
A richer toolset built on top of the *augmented* synthetic_finance.db.  
The tools are intentionally split so that solving the task requires
multiple sequential calls (≥ 2 hops).

Key conventions
---------------
1. The location of the SQLite DB can be overridden via the FINANCE_DB_PATH
   environment variable; otherwise defaults to "synthetic_finance.db" in
   the current working directory.
2. All connections are opened in *read-only* mode to prevent accidental
   writes during inference.
"""

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic finance DB."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{_DB_PATH}'. "
            "Run synthetic_db_generator_augmented.py first or point the "
            "FINANCE_DB_PATH environment variable to the correct file."
        )
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Core tools (required to answer the question) ------------------------------
# ---------------------------------------------------------------------------

def list_active_plans_by_scope(scope_name: str) -> List[Tuple[int, str]]:
    """
    Return a list of (plan_id, plan_name) pairs for *active* pension plans
    whose scope matches the supplied `scope_name` (e.g. "International").
    """
    query = (
        """
        SELECT p.id, p.plan_name
        FROM plans p
        JOIN plan_scopes s ON s.id = p.plan_scope_id
        WHERE s.name = ? AND p.is_active = 1
        ORDER BY p.plan_name
        """
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (scope_name,))
        rows = cur.fetchall()
    return [(int(pid), str(name)) for pid, name in rows]


def get_expected_return_range_for_plan(plan_id: int, fiscal_year: int) -> Tuple[float, float]:
    """
    For the given `plan_id` and `fiscal_year`, retrieve the (low_rate, high_rate)
    pair of the expected return on plan assets.  Rates are expressed as raw
    percentages (e.g. 2.25 represents 2.25%).
    """
    query = (
        """
        SELECT r.low_rate, r.high_rate
        FROM expected_return_rates r
        JOIN fiscal_years fy ON fy.id = r.fiscal_year_id
        WHERE r.plan_id = ? AND fy.year = ?
        LIMIT 1
        """
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (plan_id, fiscal_year))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No expected return data for plan_id={plan_id} in fiscal_year={fiscal_year}."
            )
    return float(row[0]), float(row[1])


def compute_min_low_max_high(ranges: List[Tuple[float, float]]) -> Tuple[float, float]:
    """
    Given a list of (low_rate, high_rate) tuples, compute the overall minimum
    of the low rates and the maximum of the high rates.  Returns a tuple
    (min_low, max_high).
    """
    if not ranges:
        raise ValueError("Input 'ranges' must contain at least one (low, high) pair.")
    lows, highs = zip(*ranges)
    return min(lows), max(highs)


def compute_average_rate(low_rate: float, high_rate: float) -> str:
    """
    Compute the arithmetic mean of `low_rate` and `high_rate`, round to two
    decimal places, and append a percent sign.  Example: 2.25 & 7.00 → "4.62%".
    """
    average = (low_rate + high_rate) / 2.0
    return f"{average:.2f}%"


# ---------------------------------------------------------------------------
# Supplementary / distractor tools (NOT needed for the correct answer) ------
# ---------------------------------------------------------------------------

def get_currency_rate(currency: str, year: int) -> float:
    """
    Retrieve the average conversion rate to USD for the specified `currency`
    and `year`.  This information is irrelevant to the current task but may
    appear tempting to an uninformed agent.
    """
    query = (
        "SELECT rate_to_usd FROM currency_rates WHERE currency = ? AND year = ? LIMIT 1;"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (currency.upper(), year))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No currency rate found for {currency=} and {year=}")
    return float(row[0])


def get_plan_country(plan_id: int) -> str:
    """
    Return the ISO-3166 country code associated with an international pension
    `plan_id`.  Mainly included as potential noise.
    """
    query = "SELECT country_code FROM plans WHERE id = ? LIMIT 1;"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (plan_id,))
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(f"Plan {plan_id} does not exist or has no country code.")
    return str(row[0])


__all__ = [
    "list_active_plans_by_scope",
    "get_expected_return_range_for_plan",
    "compute_min_low_max_high",
    "compute_average_rate",
    # Noise tools
    "get_currency_rate",
    "get_plan_country",
]