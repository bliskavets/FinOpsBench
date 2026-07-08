"""tools_augmented.py
A richer collection of *tools* that wrap the augmented SQLite database built by
`synthetic_db_generator_augmented.py`.  Some of the helpers are directly useful
for the question at hand (computing the % change in expected volatility between
2007 and 2008), while others expose distracting but realistic finance data in
order to increase the reasoning space an agent has to navigate.

NOTE:  All public functions are intended to be used as *tools* within the
`smod_agents` Tool Calling framework: they have simple, deterministic
behaviour, free of side-effects, and raise clear exceptions on error.
"""
from __future__ import annotations

import sqlite3
from math import floor
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# CONSTANTS & INTERNAL UTILITIES
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a *new* SQLite connection to the augmented database."""
    return sqlite3.connect(str(DB_PATH))


# ---------------------------------------------------------------------------
# PRIMARY DOMAIN TOOLS – relevant to the final answer
# ---------------------------------------------------------------------------

def get_metric_id(metric_name: str) -> int:
    """Return the internal *metric_id* for a given metric *name*.

    Example: ``get_metric_id("expected_volatility")`` → ``1`` (depending on DB).
    Raises ``ValueError`` if the metric is unknown.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT metric_id FROM assumption_metrics WHERE name = ?", (metric_name,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in database.")
    return int(row[0])


def get_year_id(year: int) -> int:
    """Return the surrogate *year_id* for a calendar *year* (e.g. 2008 → 3).
    Raises ``ValueError`` if the year is absent.
    """
    with _get_connection() as conn:
        cur = conn.execute("SELECT year_id FROM fiscal_years WHERE year = ?", (year,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year '{year}' not present in database.")
    return int(row[0])


def get_option_assumption_value(year: int, metric_name: str) -> float:
    """Return the *value* for a specific ``metric_name`` in a given fiscal
    *year*.

    Internally this function resolves the foreign-key identifiers and then
    queries ``option_assumption_values``.  It is a generic accessor that works
    for **any** metric inserted into the database.
    """
    year_id = get_year_id(year)
    metric_id = get_metric_id(metric_name)

    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT value
            FROM option_assumption_values
            WHERE year_id = ? AND metric_id = ?
            """,
            (year_id, metric_id),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No value recorded for metric '{metric_name}' in fiscal year {year}."
        )
    return float(row[0])


def compute_percentage_change(new_value: float, old_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value* (expressed in %)."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing % change.")
    return (new_value - old_value) / old_value * 100.0


def floor_to_one_decimal(value: float) -> str:
    """Floor *value* to one decimal place and append a percent sign.

    Example: 4.574 → "4.5%".
    """
    floored = floor(value * 10) / 10
    return f"{floored:.1f}%"


# Convenience thin-wrapper (still requires two hops if caller wants to be fancy)

def get_expected_volatility_ratio(year: int) -> float:
    """Return expected volatility for *year* (ratio, e.g. 0.3845)."""
    return get_option_assumption_value(year, "expected_volatility")


# ---------------------------------------------------------------------------
# SECONDARY / DISTRACTION TOOLS – *not* needed for the target answer
# ---------------------------------------------------------------------------

def get_dividend_yield_percent(year: int) -> float:
    """Return dividend yield for *year* as a percentage (e.g. 3.75 for 3.75%)."""
    return get_option_assumption_value(year, "dividend_yield")


def get_weighted_average_fair_value(year: int) -> float:
    """Return weighted-average fair value of options granted in USD for *year*."""
    return get_option_assumption_value(year, "weighted_average_fair_value")


def list_metrics_for_year(year: int) -> List[str]:
    """List all metric *names* that have recorded values for a given *year*."""
    yid = get_year_id(year)
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT m.name
            FROM option_assumption_values v
            JOIN assumption_metrics m ON m.metric_id = v.metric_id
            WHERE v.year_id = ?
            ORDER BY m.name
            """,
            (yid,),
        )
        return [row[0] for row in cur.fetchall()]


def list_years_with_metric(metric_name: str) -> List[int]:
    """Return a sorted list of fiscal years that contain *metric_name*."""
    mid = get_metric_id(metric_name)
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT fy.year
            FROM option_assumption_values v
            JOIN fiscal_years fy ON fy.year_id = v.year_id
            WHERE v.metric_id = ?
            ORDER BY fy.year
            """,
            (mid,),
        )
        return [row[0] for row in cur.fetchall()]


def get_market_closing_price(year: int) -> float:
    """Noise helper – return synthetic closing price of the company stock for *year*."""
    yid = get_year_id(year)
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT value FROM market_data WHERE year_id = ? AND data_key = 'closing_price'",
            (yid,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No market data for year {year}.")
    return float(row[0])


# ---------------------------------------------------------------------------
# SMALL SELF-TEST (optional; ignored by harness)
# ---------------------------------------------------------------------------
if __name__ == "__main__":  # pragma: no cover
    vol_08 = get_expected_volatility_ratio(2008)
    vol_07 = get_expected_volatility_ratio(2007)
    pct = compute_percentage_change(vol_08, vol_07)
    print("2007→2008 expected volatility change:", floor_to_one_decimal(pct))
