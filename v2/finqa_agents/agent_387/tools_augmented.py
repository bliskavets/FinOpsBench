"""tools_augmented.py

Augmented collection of tool functions that sit on top of the *augmented* version
of the synthetic_finance.db database created by
`synthetic_db_generator_augmented.py`.

Design principles
-----------------
1.  No raw SQL or unrestricted database handle is exposed.  Each function is an
    intentionally narrow abstraction that an agent may chain together to reach
    the final answer.
2.  The correct solution path requires **several hops**.  Concretely, the agent
    must:
       a) discover the relevant reporting date (2015-12-31) via a *listing*
          helper;
       b) obtain the list of product codes that constitute the home-equity
          portfolio;
       c) pull the individual notionals for each product *and* for the HELOC
          slice;
       d) aggregate them to compute the percentage.
3.  Additional, non-essential tools are included as red herrings.

All monetary amounts are returned in **billions of U.S. dollars** to match the
source narrative.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

# Path to the SQLite DB lives right next to this file (created beforehand by the
# generator script).
_DB_PATH = Path(__file__).with_suffix(".db").with_name("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helper – NOT exported
# ---------------------------------------------------------------------------

def _run_query_single_column(sql: str, params=()) -> List:
    """Execute *sql* with *params* and return the first column for all rows."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return [row[0] for row in cur.fetchall()]


def _run_query_scalar(sql: str, params=()) -> Optional[float]:
    """Execute *sql* with *params* and return a single scalar (first row/col)."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        return row[0] if row else None


# ---------------------------------------------------------------------------
# Core task – Home-equity portfolio tools
# ---------------------------------------------------------------------------


def list_reporting_period_end_dates() -> List[str]:
    """Return all period-end dates (ISO-8601, YYYY-MM-DD) for which balances are
    stored.  Helpful for the agent to discover the schedule of available
    snapshots before requesting a specific one."""
    return _run_query_single_column(
        "SELECT period_end FROM reporting_periods ORDER BY period_end;"
    )


def list_home_equity_product_codes() -> List[str]:
    """Return product codes that belong to Citi's home-equity portfolio.  Typical
    values include ``FIXED`` and ``HELOC``.  The agent can iterate over these
    codes to fetch individual notionals and compute portfolio totals."""
    return _run_query_single_column(
        "SELECT product_code FROM loan_products ORDER BY product_code;"
    )


def get_home_equity_notional(period_end: str, product_code: str) -> float:
    """Return the outstanding balance (in billions) for *product_code* at
    *period_end*.

    If either the period or code does not exist, ``0.0`` is returned to keep
    the interface simple for an LLM."""
    value = _run_query_scalar(
        """
        SELECT heb.notional_bil
        FROM home_equity_balances AS heb
        JOIN reporting_periods AS rp   ON rp.id  = heb.period_id
        JOIN loan_products      AS lp  ON lp.id  = heb.product_id
        WHERE rp.period_end = ? AND lp.product_code = ?;""",
        (period_end, product_code),
    )
    return float(value) if value is not None else 0.0


# ---------------------------------------------------------------------------
# Supplementary / distractor tools – may lure a naive agent
# ---------------------------------------------------------------------------


def list_consumer_mortgage_segments() -> List[str]:
    """Return the consumer-mortgage credit segments stored in the DB
    (e.g., Prime, Sub-Prime).  Not needed for the home-equity question."""
    return _run_query_single_column(
        "SELECT DISTINCT segment FROM consumer_mortgage_balances ORDER BY segment;"
    )


def get_consumer_mortgage_notional(period_end: str, segment: str) -> float:
    """Return notional (in billions) for a consumer-mortgage *segment* at
    *period_end*.  Purely a distraction."""
    value = _run_query_scalar(
        """
        SELECT cmb.notional_bil
        FROM consumer_mortgage_balances AS cmb
        JOIN reporting_periods AS rp ON rp.id = cmb.period_id
        WHERE rp.period_end = ? AND cmb.segment = ?;""",
        (period_end, segment),
    )
    return float(value) if value is not None else 0.0


def list_auto_brands() -> List[str]:
    """Return car brands present in the *auto_loan_balances* table (distractor)."""
    return _run_query_single_column(
        "SELECT DISTINCT brand FROM auto_loan_balances ORDER BY brand;"
    )


def get_auto_loan_notional(period_end: str, brand: str) -> float:
    """Return notional (in billions) for *brand* auto loans at *period_end*.
    Again, irrelevant to the task."""
    value = _run_query_scalar(
        """
        SELECT alb.notional_bil
        FROM auto_loan_balances AS alb
        JOIN reporting_periods AS rp ON rp.id = alb.period_id
        WHERE rp.period_end = ? AND alb.brand = ?;""",
        (period_end, brand),
    )
    return float(value) if value is not None else 0.0


__all__ = [
    # Core task
    "list_reporting_period_end_dates",
    "list_home_equity_product_codes",
    "get_home_equity_notional",
    # Distractors
    "list_consumer_mortgage_segments",
    "get_consumer_mortgage_notional",
    "list_auto_brands",
    "get_auto_loan_notional",
]
