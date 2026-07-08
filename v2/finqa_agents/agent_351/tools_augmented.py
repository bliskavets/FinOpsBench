"""tools_augmented.py
Extended toolset that works with the *augmented* synthetic_finance.db produced
by `synthetic_db_generator_augmented.py`.

The philosophy behind this module is the same as in the original `tools.py` —
expose *business–meaningful* abstractions instead of raw SQL access.  However,
we now provide a richer surface area:

1.  Core tools that are *sufficient* to compute the requested answer
    (current-maturities amount and the total long-term debt amount).
2.  Supporting tools that allow the agent to obtain the same values in a more
    round-about way, e.g. by aggregating the detailed amortisation schedule.
3.  Distraction tools that surface appealing but irrelevant metrics.

All functions open a fresh read-only SQLite connection under the hood so that
callers don’t have to manage connection state.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Any

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _fetch_one(query: str, params: Tuple[Any, ...] = ()) -> Any:
    """Run a query expected to return a *single* scalar value."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows for query: %s" % query)
        return row[0]


# ---------------------------------------------------------------------------
# 1.  CORE  TOOLS  —  *actually needed* to build the correct answer
# ---------------------------------------------------------------------------

def get_current_maturities_amount() -> int:
    """Return the amount (in thousands) of long-term debt due within 12 months."""
    query = """
        SELECT amount_thousands
        FROM summary_metrics
        WHERE metric = 'current_maturities_of_long_term_debt'
    """
    return _fetch_one(query)


def get_total_long_term_debt_maturities() -> int:
    """Return the *total* scheduled maturities of long-term debt (in thousands)."""
    query = """
        SELECT amount_thousands
        FROM summary_metrics
        WHERE metric = 'total_scheduled_maturities_of_long_term_debt'
    """
    return _fetch_one(query)


# ---------------------------------------------------------------------------
# 2.  SUPPORTING  TOOLS  —  allow an agent to obtain the same numbers but via
#                         additional hops / aggregation logic.
# ---------------------------------------------------------------------------

def list_debt_instruments() -> List[Tuple[str, str]]:
    """
    Return a list of “interesting” debt instruments as (instrument_code,
    instrument_type).  Purely informational.
    """
    query = "SELECT instrument_code, instrument_type FROM debt_instruments"
    with sqlite3.connect(_DB_PATH) as conn:
        return conn.execute(query).fetchall()


def get_schedule_for_instrument(instrument_code: str) -> List[Tuple[int, int]]:
    """
    Retrieve the amortisation schedule for a single instrument.

    Returns a list of (fiscal_year, due_thousands) tuples **ordered by year**.
    """
    query = (
        """
        SELECT fiscal_year, due_thousands
        FROM amortization_schedule AS s
        JOIN debt_instruments AS d ON d.instrument_id = s.instrument_id
        WHERE d.instrument_code = ?
        ORDER BY fiscal_year
        """
    )
    with sqlite3.connect(_DB_PATH) as conn:
        return conn.execute(query, (instrument_code,)).fetchall()


def aggregate_due_by_year() -> List[Tuple[int, int]]:
    """
    Return a consolidated maturity schedule aggregated across all instruments.

    The list items are (fiscal_year, total_due_thousands) sorted by year.
    """
    query = (
        """
        SELECT fiscal_year, SUM(due_thousands) AS total_due
        FROM amortization_schedule
        GROUP BY fiscal_year
        ORDER BY fiscal_year
        """
    )
    with sqlite3.connect(_DB_PATH) as conn:
        return conn.execute(query).fetchall()


def get_total_due_in_year(fiscal_year: int) -> int:
    """Convenience wrapper to pull *aggregate* amount due in a single year."""
    query = (
        """
        SELECT SUM(due_thousands)
        FROM amortization_schedule
        WHERE fiscal_year = ?
        """
    )
    return _fetch_one(query, (fiscal_year,))


# ---------------------------------------------------------------------------
# 3.  DISTRACTION  TOOLS  —  domain-plausible but NOT needed for the answer.
# ---------------------------------------------------------------------------

def get_weighted_average_interest_rate(year: int) -> float:
    """Return the company-wide weighted-average debt coupon (in %) for a year."""
    if year not in (2015, 2016):
        raise ValueError("Interest-rate metric only stored for 2015–2016.")
    bps = _fetch_one(
        """
        SELECT amount_thousands
        FROM summary_metrics
        WHERE metric = ?
        """,
        (f"weighted_average_interest_rate_{year}",),
    )
    return bps / 100  # convert from basis points to percent (e.g. 160 → 1.6)


def get_commitment_fee_rate_bps() -> int:
    """Return the revolving-facility commitment fee in basis points."""
    query = "SELECT amount_thousands FROM summary_metrics WHERE metric = 'commitment_fee_bps'"
    return _fetch_one(query)


def query_rate_grid(leverage_ratio: float) -> Tuple[int, int]:
    """
    Given a leverage ratio, return (libor_margin_bps, base_margin_bps) according
    to the pricing grid.  (Pure distraction relative to the task.)
    """
    query = (
        """
        SELECT libor_margin_bps, base_margin_bps
        FROM rate_grid
        WHERE ? >= leverage_ratio_low AND ? < leverage_ratio_high
        LIMIT 1
        """
    )
    with sqlite3.connect(_DB_PATH) as conn:
        row = conn.execute(query, (leverage_ratio, leverage_ratio)).fetchone()
    if row is None:
        raise ValueError("Leverage ratio out of grid range.")
    return row


# ---------------------------------------------------------------------------
# Handy list of *exported* callables for agent tool registration.
# ---------------------------------------------------------------------------
__all__ = [
    # Core
    "get_current_maturities_amount",
    "get_total_long_term_debt_maturities",
    # Supporting
    "list_debt_instruments",
    "get_schedule_for_instrument",
    "aggregate_due_by_year",
    "get_total_due_in_year",
    # Distractions
    "get_weighted_average_interest_rate",
    "get_commitment_fee_rate_bps",
    "query_rate_grid",
]
